import asyncio
import json
import os
from datetime import datetime
from dotenv import load_dotenv
from aiogram import Bot
import yandexcloud
from yandex.cloud.compute.v1.instance_service_pb2_grpc import InstanceServiceStub
from yandex.cloud.compute.v1.instance_service_pb2 import ListInstancesRequest, StopInstanceRequest

# --- ЗАГРУЗКА НАСТРОЕК ---
load_dotenv()

TG_TOKEN = os.getenv('TG_TOKEN') 
USER_ID = os.getenv('USER_ID') 
FOLDER_ID = os.getenv('FOLDER_ID')
COST_PER_HOUR = float(os.getenv('COST_PER_HOUR', 1.5))
KEY_FILE = os.getenv('KEY_FILE', 'key.json') 
# -------------------------

async def check_cloud():
    # Проверка на наличие токена, чтобы бот не падал с ошибкой
    if not TG_TOKEN:
        print("Ошибка: TG_TOKEN не найден в переменых окружения!")
        return

    bot = Bot(token=TG_TOKEN)
    
    # Авторизация в Яндексе через переменную пути к файлу
    try:
        with open(KEY_FILE, 'r') as f:
            key_data = json.load(f)
        sdk = yandexcloud.SDK(service_account_key=key_data)
        instance_service = sdk.client(InstanceServiceStub)
    except FileNotFoundError:
        print(f"Ошибка: Файл ключа {KEY_FILE} не найден!")
        return

    # Проверка ресурсов
    response = instance_service.List(ListInstancesRequest(folder_id=FOLDER_ID))
    current_hour = datetime.now().hour
    is_night = current_hour >= 21 or current_hour < 9 

    report = []
    for inst in response.instances:
        if is_night and inst.status == 2:
            hours_to_save = (24 - current_hour + 9) % 24
            money_saved = hours_to_save * COST_PER_HOUR
            
            instance_service.Stop(StopInstanceRequest(instance_id=inst.id))
            report.append(f"🌙 <b>{inst.name}</b> остановлен. Экономия: {money_saved:.2f} руб.")
        
        elif not is_night and inst.status == 2:
            report.append(f"☀️ <b>{inst.name}</b> работает.")
        
        elif inst.status != 2:
            report.append(f"💤 <b>{inst.name}</b> выключен.")

    if report:
        full_message = "<b>📊 Отчет CASS (SaaS MVP):</b>\n\n" + "\n".join(report)
    else:
        full_message = "✅ Серверов не найдено."
    
    await bot.send_message(chat_id=USER_ID, text=full_message, parse_mode="HTML")
    await bot.session.close()

if __name__ == "__main__":
    asyncio.run(check_cloud())
