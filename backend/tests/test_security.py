from app.security import mask_pii, is_stop

def test_phone_and_pin_masked():
    masked=mask_pii("Call 9876543210, pincode 560038")
    assert "9876543210" not in masked and "560038" not in masked

def test_stop():
    assert is_stop("STOP")
    assert not is_stop("please stop delivery")
