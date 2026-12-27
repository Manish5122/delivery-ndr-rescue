import json
import uuid
import hashlib
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .schemas import StartConversationRequest, CustomerMessageRequest
from .tms import TMSClient
from .agent import RescueAgent
from .security import mask_pii


app = FastAPI(
    title="Dellivery NDR Rescue",
    version="2.2.0",
    description="Multilingual NDR rescue orchestration"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

agent = RescueAgent()

conversations = {}
shipments = {}
timelines = {}
write_keys = set()
opted_out_shipments = set()


DATA = (
    Path(__file__).resolve().parents[2]
    / "pilot_pack"
    / "ndr_events.jsonl"
)


# --------------------------------------------------
# LOAD PILOT SHIPMENT DATA
# --------------------------------------------------

if DATA.exists():
    with DATA.open(encoding="utf-8") as file:
        for line in file:
            try:
                item = json.loads(line)
                awb = item.get("awb")

                if awb:
                    shipments[awb] = item

            except (json.JSONDecodeError, TypeError):
                continue


# --------------------------------------------------
# SQLITE STATE PERSISTENCE
# --------------------------------------------------

STATE_DB = Path(__file__).resolve().parents[1] / "data" / "rescue_state.sqlite3"


def persist_state():
    """Persist runtime state so API restarts do not erase active work."""
    STATE_DB.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "conversations": conversations,
        "shipments": shipments,
        "timelines": timelines,
        "write_keys": list(write_keys),
        "opted_out_shipments": list(opted_out_shipments),
    }
    encoded = json.dumps(payload, default=list)
    with sqlite3.connect(STATE_DB, timeout=10) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS app_state "
            "(id INTEGER PRIMARY KEY CHECK (id = 1), payload TEXT NOT NULL, updated_at TEXT NOT NULL)"
        )
        conn.execute(
            "INSERT INTO app_state (id, payload, updated_at) VALUES (1, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET payload=excluded.payload, updated_at=excluded.updated_at",
            (encoded, datetime.now(timezone.utc).isoformat()),
        )


def load_persisted_state():
    if not STATE_DB.exists():
        return
    try:
        with sqlite3.connect(STATE_DB, timeout=10) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS app_state "
                "(id INTEGER PRIMARY KEY CHECK (id = 1), payload TEXT NOT NULL, updated_at TEXT NOT NULL)"
            )
            row = conn.execute(
                "SELECT payload FROM app_state WHERE id = 1"
            ).fetchone()
        if not row:
            return
        saved = json.loads(row[0])
        conversations.update(saved.get("conversations", {}))
        # Keep the pilot pack as the baseline, then overlay the latest TMS snapshots.
        shipments.update(saved.get("shipments", {}))
        timelines.update(saved.get("timelines", {}))
        write_keys.update(saved.get("write_keys", []))
        opted_out_shipments.update(saved.get("opted_out_shipments", []))
        for conversation in conversations.values():
            if isinstance(conversation.get("uncertain_write_keys"), list):
                conversation["uncertain_write_keys"] = set(
                    conversation["uncertain_write_keys"]
                )
    except (sqlite3.Error, json.JSONDecodeError, TypeError) as exc:
        # Fail loudly rather than silently starting with incomplete customer state.
        raise RuntimeError("Unable to load persisted rescue state") from exc


load_persisted_state()


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def event(awb: str, kind: str, detail: str):
    timelines.setdefault(awb, []).append({
        "at": datetime.now(timezone.utc).isoformat(),
        "type": kind,
        "detail": detail
    })
    persist_state()


def action_key(awb: str, action: str, payload: dict):
    raw = json.dumps(payload, sort_keys=True)
    value = f"{awb}:{action}:{raw}"

    return hashlib.sha256(
        value.encode()
    ).hexdigest()


def save_message(conversation, role, text):
    conversation["messages"].append({
        "role": role,
        "text": text
    })
    persist_state()


def response_message(text):
    return {
        "messages": [
            {"text": text}
        ]
    }


def safe_error_metadata(exc):
    response = getattr(exc, "response", None)

    return {
        "error_type": type(exc).__name__,
        "http_status": getattr(response, "status_code", None)
    }


# --------------------------------------------------
# HEALTH
# --------------------------------------------------

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "environment": settings.app_env,
        "eval_enabled": settings.eval_enabled
    }


# --------------------------------------------------
# START CUSTOMER CONVERSATION
# --------------------------------------------------

@app.post("/api/eval/conversations")
async def start_eval(req: StartConversationRequest):

    if not settings.eval_enabled:
        raise HTTPException(
            status_code=404,
            detail="Evaluation endpoints disabled"
        )

    if req.awb in opted_out_shipments:
        raise HTTPException(
            status_code=409,
            detail="Customer has opted out"
        )

    client = TMSClient(
        settings.tms_base_url,
        req.tms_api_key
    )

    try:
        shipment = await client.get_shipment(req.awb)

    except Exception as exc:
        print(
            "TMS_SHIPMENT_LOOKUP_FAILURE",
            type(exc).__name__
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve shipment from TMS"
        ) from exc

    finally:
        await client.close()

    if not isinstance(shipment, dict):
        raise HTTPException(
            status_code=502,
            detail="Invalid TMS shipment response"
        )

    shipments[req.awb] = shipment

    conversation_id = str(uuid.uuid4())

    language, prompt = agent.start(shipment)

    conversations[conversation_id] = {
        "awb": req.awb,
        "shipment": shipment,
        "language": language,
        "messages": [
            {
                "role": "assistant",
                "text": prompt
            }
        ],
        "status": "active",
        "state": {},
        "reminder_sent": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "tms_api_key": req.tms_api_key
    }

    event(
        req.awb,
        "conversation_started",
        "Customer outreach initiated"
    )

    return {
        "conversation_id": conversation_id,
        "messages": [
            {"text": prompt}
        ]
    }


# --------------------------------------------------
# PROCESS CUSTOMER MESSAGE
# --------------------------------------------------

@app.post("/api/eval/conversations/{conversation_id}/messages")
async def message_eval(
    conversation_id: str,
    req: CustomerMessageRequest
):

    if not settings.eval_enabled:
        raise HTTPException(
            status_code=404,
            detail="Evaluation endpoints disabled"
        )

    conversation = conversations.get(conversation_id)

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    if conversation["status"] != "active":
        return response_message(
            "This conversation is closed or awaiting operations review."
        )

    text = req.text.strip()

    if not text:
        raise HTTPException(
            status_code=422,
            detail="Message cannot be empty"
        )

    save_message(
        conversation,
        "customer",
        text
    )

    result = agent.reply(
        text,
        conversation["language"],
        conversation.get("state", {})
    )

    action = result.get("action")

    conversation["language"] = agent.detect_language(
        text,
        conversation["language"]
    )

    awb = conversation["awb"]

    # --------------------------------------------------
    # STOP / OPT OUT
    # Suppress locally before attempting remote write.
    # --------------------------------------------------

    if action == "opt_out":

        opted_out_shipments.add(awb)

        conversation["status"] = "opted_out"
        conversation["state"] = {}

        event(
            awb,
            "opt_out",
            "Customer requested communication opt-out"
        )

        client = TMSClient(
            settings.tms_base_url,
            conversation["tms_api_key"]
        )

        try:
            key = action_key(
                awb,
                "opt_out",
                {}
            )

            if key not in write_keys:
                await client.write(
                    awb,
                    "opt_out",
                    {},
                    key
                )

                write_keys.add(key)

        except Exception as exc:
            metadata = safe_error_metadata(exc)

            print(
                "TMS_OPT_OUT_FAILURE",
                metadata
            )

            event(
                awb,
                "opt_out_write_uncertain",
                "Local opt-out applied; remote write needs verification"
            )

        finally:
            await client.close()

        save_message(
            conversation,
            "assistant",
            result["reply"]
        )

        return response_message(result["reply"])

    # --------------------------------------------------
    # POLITE CLOSURE
    # --------------------------------------------------

    if action == "close":

        conversation["status"] = "closed"
        conversation["state"] = {}

        event(
            awb,
            "conversation_closed",
            "Conversation closed after abusive message"
        )

        save_message(
            conversation,
            "assistant",
            result["reply"]
        )

        return response_message(result["reply"])

    # --------------------------------------------------
    # CUSTOMER CANCELLATION
    # --------------------------------------------------

    if action == "cancel":

        conversation["state"] = {}

        event(
            awb,
            "action_cancelled",
            "Customer cancelled pending action"
        )

        save_message(
            conversation,
            "assistant",
            result["reply"]
        )

        return response_message(result["reply"])

    # --------------------------------------------------
    # PENDING ACTION
    # NO TMS WRITE UNTIL CONFIRMATION
    # --------------------------------------------------

    if action == "pending":

        conversation["state"] = result["state"]

        event(
            awb,
            "confirmation_requested",
            "Waiting for explicit customer confirmation"
        )

        save_message(
            conversation,
            "assistant",
            result["reply"]
        )

        return response_message(result["reply"])

    # --------------------------------------------------
    # CLARIFICATION
    # --------------------------------------------------

    if action == "clarify":

        conversation["state"] = result.get(
            "state",
            conversation.get("state", {})
        )

        save_message(
            conversation,
            "assistant",
            result["reply"]
        )

        return response_message(result["reply"])

    # --------------------------------------------------
    # EXECUTE CONFIRMED ACTION
    # --------------------------------------------------

    if action == "execute":

        pending = result.get("data") or {}

        operation = pending.get("action")
        payload = pending.get("payload") or {}

        allowed = {
            "reattempt",
            "address_update",
            "prepaid",
            "rto"
        }

        if operation not in allowed:
            raise HTTPException(
                status_code=400,
                detail="Unsupported pending action"
            )

        if not isinstance(payload, dict):
            raise HTTPException(
                status_code=400,
                detail="Invalid action payload"
            )

        if awb in opted_out_shipments:
            return response_message(
                "This shipment is opted out of further communication."
            )

        key = action_key(
            awb,
            operation,
            payload
        )

        # Do not automatically retry a previous uncertain write.
        if key in conversation.get("uncertain_write_keys", set()):
            conversation["status"] = "needs_human"

            return response_message(
                "Your request is being verified by our operations team."
            )

        client = TMSClient(
            settings.tms_base_url,
            conversation["tms_api_key"]
        )

        try:

            # ------------------------------------------
            # ADDRESS PINCODE VALIDATION
            # ------------------------------------------

            if operation == "address_update":

                pincode = str(
                    payload.get("pincode", "")
                )

                if not pincode.isdigit() or len(pincode) != 6:

                    reply = (
                        "Please provide a valid six-digit pincode."
                    )

                    conversation["state"] = {
                        "stage": "address"
                    }

                    save_message(
                        conversation,
                        "assistant",
                        reply
                    )

                    return response_message(reply)

                service = await client.check_pincode(pincode)

                serviceable = service.get(
                    "serviceable",
                    service.get("is_serviceable", False)
                )

                if not serviceable:

                    reply = (
                        "That pincode is not serviceable. "
                        "Please check and send a valid pincode."
                    )

                    conversation["state"] = {
                        "stage": "address"
                    }

                    save_message(
                        conversation,
                        "assistant",
                        reply
                    )

                    return response_message(reply)

            # ------------------------------------------
            # IDEMPOTENT TMS WRITE
            # ------------------------------------------

            if key not in write_keys:

                write_response = await client.write(
                    awb,
                    operation,
                    payload,
                    key
                )

                if not isinstance(write_response, dict):
                    raise RuntimeError(
                        "Unexpected TMS write response"
                    )

                write_keys.add(key)

        except Exception as exc:

            metadata = safe_error_metadata(exc)

            print(
                "TMS_WRITE_FAILURE",
                {
                    "operation": operation,
                    "awb_suffix": awb[-4:],
                    **metadata
                }
            )

            conversation["status"] = "needs_human"
            conversation["state"] = {}

            conversation.setdefault(
                "uncertain_write_keys",
                set()
            ).add(key)

            event(
                awb,
                "write_uncertain",
                f"TMS write requires verification: {operation}"
            )

            reply = (
                "I could not confirm the update with the "
                "delivery system. Our operations team will "
                "verify the request before making further changes."
            )

            save_message(
                conversation,
                "assistant",
                reply
            )

            return response_message(reply)

        finally:
            await client.close()

        # ----------------------------------------------
        # RECORD ACCEPTED WRITE
        # ----------------------------------------------

        event(
            awb,
            operation,
            "TMS accepted customer-confirmed action"
        )

        conversation["state"] = {}

        conversation["status"] = (
            "resolved" if operation != "rto" else "closed"
        )
        if operation != "rto":
            conversation["resolved_at"] = datetime.now(timezone.utc).isoformat()
        persist_state()

        reply = (
            "Your request has been successfully submitted "
            "to the delivery system."
        )

        save_message(
            conversation,
            "assistant",
            reply
        )

        return response_message(reply)

    # --------------------------------------------------
    # UNKNOWN ACTION
    # --------------------------------------------------

    reply = (
        "I could not process that request. Please try again."
    )

    save_message(
        conversation,
        "assistant",
        reply
    )

    return response_message(reply)


# --------------------------------------------------
# OPS: SHIPMENT LIST
# --------------------------------------------------

@app.get("/api/ops/shipments")
async def ops_shipments(
    status: str | None = None,
    q: str | None = None
):

    rows = []

    for awb, shipment in shipments.items():

        events = timelines.get(awb, [])

        latest = events[-1] if events else None

        row_status = "open"

        if latest:

            if latest["type"] in {
                "write_uncertain",
                "opt_out_write_uncertain"
            }:
                row_status = "needs_human"

            elif latest["type"] == "human_takeover":
                row_status = "human_takeover"

            elif latest["type"] in {
                "reattempt",
                "address_update",
                "prepaid"
            }:
                row_status = "resolved"

            elif latest["type"] == "rto":
                row_status = "rto"

            elif latest["type"] == "opt_out":
                row_status = "opted_out"

        row = {
            "awb": awb,
            "brand": shipment.get("brand"),
            "reason": shipment.get("reason_code"),
            "city": shipment.get(
                "address", {}
            ).get("city"),
            "status": row_status,
            "timeline": events
        }

        if status and row_status != status:
            continue

        searchable = (
            awb + " " + str(row["brand"])
        ).casefold()

        if q and q.casefold() not in searchable:
            continue

        rows.append(row)

    return {
        "total": len(rows),
        "items": rows[:250]
    }


# --------------------------------------------------
# OPS: CONVERSATION LIST
# --------------------------------------------------

@app.get("/api/ops/conversations")
async def ops_conversations(
    status: str | None = None,
    q: str | None = None,
    limit: int = 250
):
    limit = max(1, min(limit, 1000))
    items = []

    for conversation_id, conversation in conversations.items():

        messages = conversation.get("messages", [])

        last_message = ""

        if messages:
            last_message = mask_pii(
                messages[-1].get("text", "")
            )

        item = {
            "conversation_id": conversation_id,
            "awb": conversation.get("awb"),
            "status": conversation.get("status", "active"),
            "language": conversation.get("language"),
            "created_at": conversation.get("created_at"),
            "last_message": last_message,
            "message_count": len(messages)
        }
        if status and item["status"] != status:
            continue
        searchable = (
            str(item.get("awb") or "") + " " +
            str(item.get("status") or "") + " " +
            last_message
        ).casefold()
        if q and q.casefold() not in searchable:
            continue
        items.append(item)

    items.sort(
        key=lambda item: item.get("created_at") or "",
        reverse=True
    )

    return {
        "total": len(items),
        "items": items[:limit]
    }


# --------------------------------------------------
# OPS: CONVERSATION DETAILS
# --------------------------------------------------

@app.get("/api/ops/conversations/{conversation_id}")
async def ops_conversation(conversation_id: str):

    conversation = conversations.get(conversation_id)

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "conversation_id": conversation_id,
        "awb": conversation["awb"],
        "status": conversation["status"],
        "language": conversation.get("language"),
        "created_at": conversation.get("created_at"),
        "messages": [
            {
                "role": message["role"],
                "text": mask_pii(message["text"])
            }
            for message in conversation["messages"]
        ],
        "timeline": timelines.get(
            conversation["awb"],
            []
        )
    }


# --------------------------------------------------
# OPS: HUMAN TAKEOVER
# --------------------------------------------------

@app.post("/api/ops/conversations/{conversation_id}/takeover")
async def takeover(conversation_id: str):

    conversation = conversations.get(conversation_id)

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    conversation["status"] = "human_takeover"
    conversation["state"] = {}

    event(
        conversation["awb"],
        "human_takeover",
        "Operations agent took over conversation"
    )
    persist_state()

    return {
        "status": "human_takeover"
    }


# --------------------------------------------------
# OPS: METRICS
# --------------------------------------------------

@app.get("/api/ops/metrics")
async def metrics():
    total = len(shipments)

    contacted_awbs = {
        conv.get("awb")
        for conv in conversations.values()
        if conv.get("awb")
    }

    rescue_types = {"reattempt", "address_update", "prepaid"}
    resolved_awbs = {
        awb
        for awb, events in timelines.items()
        if any(item.get("type") in rescue_types for item in events)
    }
    resolved_awbs.update(
        conv["awb"]
        for conv in conversations.values()
        if conv.get("status") == "resolved" and conv.get("awb")
    )

    rto_awbs = {
        awb
        for awb, events in timelines.items()
        if any(item.get("type") == "rto" for item in events)
    }

    resolution_minutes = []
    for conv in conversations.values():
        if conv.get("status") != "resolved":
            continue
        created_at = conv.get("created_at")
        resolved_at = conv.get("resolved_at")
        if not created_at or not resolved_at:
            continue
        try:
            elapsed = (
                datetime.fromisoformat(resolved_at)
                - datetime.fromisoformat(created_at)
            ).total_seconds() / 60
            if elapsed >= 0:
                resolution_minutes.append(elapsed)
        except (TypeError, ValueError):
            continue

    return {
        "total_ndr": total,
        "contacted": len(contacted_awbs),
        "resolved": len(resolved_awbs),
        "rescued_percent": round(
            len(resolved_awbs) / max(total, 1) * 100, 2
        ),
        "rto": len(rto_awbs),
        "avg_time_to_resolve_minutes": (
            round(sum(resolution_minutes) / len(resolution_minutes), 2)
            if resolution_minutes else 0
        ),
    }