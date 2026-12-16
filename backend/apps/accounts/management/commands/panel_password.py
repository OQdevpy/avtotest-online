"""Admin panel uchun parol qo'yish: `python manage.py panel_password +998901234567`.

Parol ikki marta yashirin so'raladi (terminal tarixida qolmaydi). Faqat shef
(`admin`), `operator` yoki superuser hisobiga qo'yiladi. `--off` parolni olib
tashlaydi — shundan so'ng faqat Telegram orqali kirish qoladi.
"""

from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import User, normalize_phone
from apps.accounts.panel_login import can_use_panel

# Panel parolini umumiy (6 belgi) qoidadan qattiqroq qilamiz.
MIN_LENGTH = 10


class Command(BaseCommand):
    help = "Admin panelga login (telefon) + parol bilan kirish uchun parol qo'yadi."

    def add_arguments(self, parser):
        parser.add_argument("phone", help="Shef yoki operator telefon raqami (+998...)")
        parser.add_argument("--off", action="store_true", help="Parolni olib tashlash")

    def handle(self, *args, phone, off, **options):
        try:
            phone = normalize_phone(phone)
        except ValidationError as exc:
            raise CommandError(exc.messages[0])
        user = User.objects.filter(phone=phone).first()
        if user is None:
            raise CommandError(f"{phone} raqamli foydalanuvchi topilmadi.")
        if not can_use_panel(user):
            raise CommandError(f"{phone} — rol: {user.get_role_display()}. "
                               "Parol faqat shef yoki operatorga qo'yiladi.")

        if off:
            user.set_unusable_password()
            user.save(update_fields=["password"])
            self.stdout.write(self.style.SUCCESS(f"{phone}: parol olib tashlandi."))
            return

        password = getpass("Yangi parol: ")
        if password != getpass("Parolni takrorlang: "):
            raise CommandError("Parollar mos kelmadi.")
        if len(password) < MIN_LENGTH:
            raise CommandError(f"Parol kamida {MIN_LENGTH} belgi bo'lsin.")
        try:
            validate_password(password, user)
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages))
        user.set_password(password)
        user.save(update_fields=["password"])
        self.stdout.write(self.style.SUCCESS(
            f"{phone} ({user.get_role_display()}): parol qo'yildi. "
            "Admin panelda login sifatida shu raqamni kiriting."))
