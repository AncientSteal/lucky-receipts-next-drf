import random
from datetime import timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from receipts.models import Receipt

User = get_user_model()


class Command(BaseCommand):
    help = 'Генерирует 5 000 пользователей и 500 000 чеков для тестов производительности'

    def handle(self, *args, **options):
        self.stdout.write("1. Создаем пользователей...")
        hashed_password = make_password(
            'testpass123')  # сразу генерим валидный пароль, чтобы не тратить время на 5000 хэширований
        users_to_create = [  # готовим список тестовых юзеров к загрузке в бд
            User(username=f'load_user_{i}', password=hashed_password)
            for i in range(5000)
        ]
        # ignore_conflicts очаровательная штука добавит в запросы ON CONFLICT DO NOTHING
        # и позволит запускать скрипт повторно без ошибок
        User.objects.bulk_create(users_to_create, batch_size=1000, ignore_conflicts=True)

        users = list(User.objects.filter(username__startswith='load_user_'))
        self.stdout.write(self.style.SUCCESS(f"Пользователей готово: {len(users)}"))

        self.stdout.write("2. Генерируем 500 000 чеков...")
        now = timezone.now()
        statuses = [Receipt.STATUS_CHECKING, Receipt.STATUS_ACCEPTED, Receipt.STATUS_REJECTED]

        receipts_batch = []
        total_receipts = 500_000
        batch_size = 5000

        for i in range(total_receipts):
            status = random.choice(statuses)
            receipts_batch.append(
                Receipt(
                    user=random.choice(users),
                    # Делаем уникальные комбинации на основе индекса i
                    fn=f"9999{i % 100:02d}0000000001",
                    fd=f"{i + 1:010d}",
                    fp=f"{(i * 7) % 1000000000:010d}",
                    purchase_date=now - timedelta(days=random.randint(1, 60)),
                    amount=Decimal(f"{random.randint(1000, 15000)}.{random.randint(0, 99):02d}"),
                    status=status,
                    reject_reason="Тестовая причина отказа" if status == Receipt.STATUS_REJECTED else None,
                )
            )

            # Когда набрали пачку 5000 штук сливаем в БД и чистим оперативку
            if len(receipts_batch) >= batch_size:
                Receipt.objects.bulk_create(receipts_batch, ignore_conflicts=True)
                receipts_batch.clear()
                if (i + 1) % 50_000 == 0:
                    self.stdout.write(f"Загружено {i + 1} / {total_receipts}...")

        if receipts_batch:
            Receipt.objects.bulk_create(receipts_batch, ignore_conflicts=True)

        self.stdout.write(self.style.SUCCESS("В базе полмиллиона чеков."))
