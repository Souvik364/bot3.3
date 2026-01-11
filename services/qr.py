import qrcode
import io
from config import config

async def generate_qr(amount: float, note: str = "Payment"):
    """
    Generates a UPI QR code. 
    If PAYMENT_UPI_ID is not set or 'fake' mode is needed, uses a test UPI ID.
    """
    upi_id = config.PAYMENT_UPI_ID or "test-merchant@upi"
    
    # Simple UPI string format
    upi_string = f"upi://pay?pa={upi_id}&pn=ModularBot&am={amount}&tn={note}&cu=INR"
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(upi_string)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    
    # Save to bytes
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='PNG')
    img_byte_arr.seek(0)
    
    return img_byte_arr
