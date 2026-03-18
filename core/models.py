from django.db import models
from django.contrib.auth.models import User
import os
import uuid

def medical_record_path(instance, filename):
    ext = filename.split('.')[-1]
    filename = f"{instance.patient.id}_{uuid.uuid4().hex}.{ext}"
    return os.path.join('medical_records/', filename)

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    is_doctor = models.BooleanField(default=False)
    is_admin = models.BooleanField(default=False)

    def __str__(self):
        if self.is_admin:
            role = 'Admin'
        elif self.is_doctor:
            role = 'Doctor'
        else:
            role = 'Patient'
        return f"{self.user.username} - {role}"

class MedicalRecord(models.Model):
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='records')
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to=medical_record_path)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    ai_analysis_status = models.CharField(max_length=100, default='Pending')
    ai_result = models.TextField(blank=True, null=True)
    diagnosis = models.TextField(blank=True, null=True)
    doctor_comments = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.title} - {self.patient.username}"

class Appointment(models.Model):
    STATUS_CHOICES = [
        ('Scheduled', 'Scheduled'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled')
    ]
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='appointments')
    doctor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='doctor_appointments')
    date = models.DateTimeField()
    reason = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='Scheduled')

    def __str__(self):
        return f"Appt: {self.patient.username} with {self.doctor.username} on {self.date}"

class AuditLog(models.Model):
    ACTIONS = [
        ('LOGIN', 'User Login'),
        ('LOGOUT', 'User Logout'),
        ('UPLOAD', 'File Upload'),
        ('VIEW', 'Record Viewed'),
        ('DIAGNOSE', 'Diagnosis Added'),
        ('DELETE', 'Record Deleted'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    action = models.CharField(max_length=50, choices=ACTIONS)
    details = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.timestamp} - {self.user} - {self.action}"
# Week 2 update