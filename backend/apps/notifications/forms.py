from django import forms

from .models import Notification

CHANNELS = (
    ("push", "Push — telefon panelida (ilova yopiq bo'lsa ham)"),
    ("toast", "Toast — ilova ochiq bo'lsa tepada qisqa xabar"),
    ("list", "Ro'yxat — ilovadagi Bildirishnomalar ro'yxatida"),
)
TARGET_FIELDS = ("push_target", "target")


def channels_field(initial=("push", "toast", "list")):
    return forms.MultipleChoiceField(
        label="Yuborish usuli", choices=CHANNELS, initial=list(initial),
        widget=forms.CheckboxSelectMultiple,
        help_text="Bir nechtasini tanlash mumkin. Masalan faqat «Toast» — ilovani hozir "
                  "ishlatayotganlarga tepada chiqadi, panelda ham, ro'yxatda ham ko'rinmaydi.",
    )


def apply_channels(data: dict) -> None:
    """`channels` ni model maydonlariga (via_push, via_toast, in_list) aylantiradi."""
    chosen = set(data.pop("channels", None) or ())
    data["via_push"] = "push" in chosen
    data["via_toast"] = "toast" in chosen
    data["in_list"] = "list" in chosen


def check_targets(form: forms.Form, data: dict) -> None:
    for f in TARGET_FIELDS:
        data[f] = data.get(f) or Notification.Target.NOTIFICATIONS
    targets = [data[f] for f in TARGET_FIELDS]
    if Notification.Target.URL in targets and not data.get("url"):
        form.add_error("url", "«Havola» uchun manzil kiriting.")
    if any(t in Notification.PARAM_TARGETS for t in targets) and not (data.get("target_param") or "").isdigit():
        form.add_error("target_param", "Tanlangan joy uchun raqam (ID) kiriting.")


class SendPushForm(forms.Form):
    """Tanlangan foydalanuvchilarga yuboriladigan xabar matni (har biriga o'z tilida)."""

    kind = forms.ChoiceField(label="Turi", choices=Notification.Kind.choices,
                             initial=Notification.Kind.INFO)
    channels = channels_field(initial=("push", "toast"))
    push_target = forms.ChoiceField(label="Push / toast bosilganda", choices=Notification.Target.choices,
                                    initial=Notification.Target.NOTIFICATIONS, required=False)
    target = forms.ChoiceField(label="Ro'yxatda bosilganda", choices=Notification.Target.choices,
                               initial=Notification.Target.NOTIFICATIONS, required=False)
    target_param = forms.CharField(label="Raqam / ID", max_length=32, required=False,
                                   help_text="Aniq dars / bilet / maqola tanlanganda.")
    url = forms.URLField(label="Havola", required=False,
                         help_text="Faqat «Havola» tanlanganda (masalan https://t.me/...).")
    title_uz = forms.CharField(label="Sarlavha (o'zbekcha)", max_length=255)
    body_uz = forms.CharField(label="Matn (o'zbekcha)", required=False,
                              widget=forms.Textarea(attrs={"rows": 3}))
    title_cry = forms.CharField(label="Sarlavha (кирилл)", max_length=255, required=False)
    body_cry = forms.CharField(label="Matn (кирилл)", required=False,
                               widget=forms.Textarea(attrs={"rows": 3}))
    title_ru = forms.CharField(label="Sarlavha (русский)", max_length=255, required=False)
    body_ru = forms.CharField(label="Matn (русский)", required=False,
                              widget=forms.Textarea(attrs={"rows": 3}))


    def clean(self):
        data = super().clean()
        check_targets(self, data)
        if "channels" in data:
            apply_channels(data)
        return data


class NotificationAdminForm(forms.ModelForm):
    channels = channels_field()

    class Meta:
        model = Notification
        exclude = ("via_push", "via_toast", "in_list")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in ("push_target", "target"):
            if f in self.fields:
                self.fields[f].required = False
        if self.instance.pk:
            i = self.instance
            self.fields["channels"].initial = [c for c, on in (
                ("push", i.via_push), ("toast", i.via_toast), ("list", i.in_list)) if on]

    def clean_target(self):
        return self.cleaned_data.get("target") or Notification.Target.NOTIFICATIONS

    def clean_push_target(self):
        return self.cleaned_data.get("push_target") or Notification.Target.NOTIFICATIONS

    def clean(self):
        data = super().clean()
        check_targets(self, data)
        if (data.get("audience") == Notification.Audience.SELECTED
                and not data.get("recipients")):
            self.add_error("recipients", "Tanlanganlarga yuborish uchun kamida bitta foydalanuvchi.")
        return data

    def save(self, commit=True):
        chosen = set(self.cleaned_data.get("channels") or ())
        self.instance.via_push = "push" in chosen
        self.instance.via_toast = "toast" in chosen
        self.instance.in_list = "list" in chosen
        return super().save(commit)
