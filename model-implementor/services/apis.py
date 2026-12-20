import httpx

API_URL = "http://127.0.0.1:8080/api/v1/accident/create"
SEND_MAIL_URL = "http://127.0.0.1:8080/api/v1/emails/send-email"
SEND_WHATSAPP_URL = "http://127.0.0.1:8080/api/v1/emails/send-whatsapp"

async def post_accident_data(data):
    async with httpx.AsyncClient() as client:
        response = await client.post(API_URL, json=data)
        return response
    
async def send_mail_async_final(latitude, longitude, severity, location, rescue_number="1122"):
    async with httpx.AsyncClient() as client:
        response = await client.post(SEND_MAIL_URL, json={"latitude": latitude, "longitude": longitude, "severity": severity, "location": location, "rescue_number": rescue_number})
        return response

async def send_whatsapp_async_final(latitude, longitude, severity, location, phone=None, rescue_number="1122"):
    async with httpx.AsyncClient() as client:
        response = await client.post(SEND_WHATSAPP_URL, json={"latitude": latitude, "longitude": longitude, "severity": severity, "location": location, "phone": phone, "rescue_number": rescue_number})
        return response