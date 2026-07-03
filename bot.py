import asyncio
import logging
import aiohttp
from aiogram import Bot
from aiogram.enums import ParseMode

# SOZLAMALAR: Ushbu joylarni o'z botingiz ma'lumotlari bilan to'ldiring
BOT_TOKEN = "8819875310:AAEJZQmh1rtkzmmMGb9MuHrmF9xYRGCr2RE"
CHANNEL_ID = "@gramnarxi1" # yoki kanal ID si, masalan: -1001234567890

# API Endpoints
CMC_API = "https://api.coinmarketcap.com/data-api/v3/cryptocurrency/detail?id=11419"
CBU_API = "https://cbu.uz/uz/arkhiv-kursov-valyut/json/USD/"

logging.basicConfig(level=logging.INFO)

async def get_prices(session):
    try:
        # CoinMarketCap'dan Gram narxini olish
        async with session.get(CMC_API) as response:
            ton_data = await response.json()
            ton_usd_price = float(ton_data['data']['statistics']['price'])
        
        # O'zbekiston Markaziy bankidan USD/UZS kursini olish
        async with session.get(CBU_API) as response:
            cbu_data = await response.json()
            usd_uzs_rate = float(cbu_data[0]['Rate'])
        
        # UZS dagi narxni hisoblash
        ton_uzs_price = ton_usd_price * usd_uzs_rate
        
        return ton_usd_price, ton_uzs_price
    except Exception as e:
        logging.error(f"Narxlarni olishda xatolik: {e}")
        return None, None

async def send_price_to_channel():
    # Bot obyektini yaratamiz
    bot = Bot(token=BOT_TOKEN)
    last_sent_price = 0.0
    
    async with aiohttp.ClientSession() as session:
        while True:
            ton_usd, ton_uzs = await get_prices(session)
            
            if ton_usd and ton_uzs:
                # Narx kamida 0.000001 $ ga o'zgarganini tekshirish
                if abs(ton_usd - last_sent_price) >= 0.000001:
                    # Narxni tin-tinigacha ko'rsatish formatida tayyorlash
                    text = f"{ton_usd:.6f}$\n{ton_uzs:,.2f} UZS".replace(",", " ")
                    
                    try:
                        # Xabarni kanalga jo'natish
                        await bot.send_message(chat_id=CHANNEL_ID, text=text)
                        logging.info(f"Kanalga yuborildi: {text.replace(chr(10), ' | ')}")
                        
                        # Yangi jo'natilgan narxni saqlab qo'yamiz
                        last_sent_price = ton_usd
                    except Exception as e:
                        logging.error(f"Kanalga xabar yuborishda xatolik (Token yoki Kanal ID noto'g'ri bo'lishi mumkin): {e}")
                else:
                    logging.info(f"Narx o'zgarmadi, yuborilmadi. Hozirgi narx: {ton_usd:.6f}$")
            
            # Har 30 soniyada takrorlash
            await asyncio.sleep(30)

from aiohttp import web
import os

async def handle(request):
    return web.Response(text="Bot ishlayapti!")

async def main():
    logging.info("Bot ishga tushdi...")
    
    # Render.com kabi tekin serverlar port talab qilgani uchun oddiy web server qo'shamiz
    app = web.Application()
    app.router.add_get('/', handle)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    
    # Asosiy bot siklini ishga tushiramiz
    await send_price_to_channel()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("Bot to'xtatildi")
