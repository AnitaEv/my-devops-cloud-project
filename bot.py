import asyncio
import json
from datetime import datetime
from aiogram import Bot
import yandexcloud
from yandex.cloud.compute.v1.instance_service_pb2_grpc import InstanceServiceStub
from yandex.cloud.compute.v1.instance_service_pb2 import ListInstancesRequest, StopInstanceRequest

# --- НАСТРОЙКИ (ДЛЯ GITHUB ЗАМЕНЕНЫ НА ПУСТЫШКИ) ---
TG_TOKEN = 'YOUR_TELEGRAM_TOKEN_HERE' 
USER_ID = 000000000 
FOLDER_ID = 'YOUR_FOLDER_ID_HERE'
COST_PER_HOUR = 1.5  # Стоимость сервера в час
# --------------------------------------------------

async def check_cloud():
    bot = Bot(token=TG_TOKEN)
    
    # Авторизация в Яндексе
    with open('key.json', 'r') as f:
        key_data = json.load(f)
    sdk = yandexcloud.SDK(service_account_key=key_data)
    instance_service = sdk.client(InstanceServiceStub)
    
    # Проверка ресурсов
    response = instance_service.List(ListInstancesRequest(folder_id=FOLDER_ID))
    current_hour = datetime.now().hour
    is_night = current_hour >= 21 or current_hour < 9 # Ночной режим с 21:00 до 09:00

    report = []
    for inst in response.instances:
        # Статус 2 — это RUNNING (работает)
        if is_night and inst.status == 2:
            # Считаем экономию до утра (до 09:00)
            hours_to_save = (24 - current_hour + 9) % 24
            money_saved = hours_to_save * COST_PER_HOUR
            
            instance_service.Stop(StopInstanceRequest(instance_id=inst.id))
            report.append(f"🌙 <b>{inst.name}</b> остановлен (ночной режим). Экономия: {money_saved:.2f} руб.")
        
        elif not is_night and inst.status == 2:
            report.append(f"☀️ <b>{inst.name}</b> работает (дневной режим).")
        
        elif inst.status != 2:
            report.append(f"💤 <b>{inst.name}</b> уже выключен.")

    # Отправка отчета в Telegram
    if report:
        full_message = "<b>📊 Отчет Cloud Guard:</b>\n\n" + "\n".join(report)
    else:
        full_message = "✅ <b>Проверил!</b> В облаке пока нет созданных серверов."
    
    await bot.send_message(chat_id=USER_ID, text=full_message, parse_mode="HTML")
    await bot.session.close()

if __name__ == "__main__":
    asyncio.run(check_cloud())

