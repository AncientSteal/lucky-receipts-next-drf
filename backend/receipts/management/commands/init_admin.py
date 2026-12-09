from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Создает суперпользователя, если он еще не существует'

    def handle(self, *args, **options):
        User = get_user_model()
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', '', 'admin1234')
            self.stdout.write(
                self.style.SUCCESS('Суперпользователь admin создан')
            )
        else:
            self.stdout.write('Суперпользователь уже существует')
