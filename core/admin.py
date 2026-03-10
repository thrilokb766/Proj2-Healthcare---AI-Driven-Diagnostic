from django.contrib import admin
from .models import Profile, MedicalRecord, Appointment

admin.site.register(Profile)
admin.site.register(MedicalRecord)
admin.site.register(Appointment)
