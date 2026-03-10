from django import forms
from django.contrib.auth.models import User
from .models import MedicalRecord, Appointment, Profile

class UserRegistrationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    is_doctor = forms.BooleanField(required=False, initial=False, label="Register as Doctor")
    is_admin = forms.BooleanField(required=False, initial=False, label="Register as Admin")

    class Meta:
        model = User
        fields = ['username', 'email', 'password']

class MedicalRecordForm(forms.ModelForm):
    class Meta:
        model = MedicalRecord
        fields = ['title', 'file']

    def clean_file(self):
        file = self.cleaned_data.get('file', False)
        if file:
            # File Type Validation
            if not file.name.lower().endswith(('.png', '.jpg', '.jpeg', '.pdf')):
                raise forms.ValidationError("Only PNG, JPG/JPEG and PDF files are allowed.")
            # File Size Validation (Max 5MB)
            if file.size > 5 * 1024 * 1024:
                raise forms.ValidationError("File size must be under 5MB.")
            return file
        raise forms.ValidationError("File is required.")

class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['doctor', 'date', 'reason']
        widgets = {
            'date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }

    def __init__(self, *args, **kwargs):
        super(AppointmentForm, self).__init__(*args, **kwargs)
        # Only allow selecting doctors
        doctor_profiles = Profile.objects.filter(is_doctor=True)
        self.fields['doctor'].queryset = User.objects.filter(id__in=doctor_profiles.values('user_id'))
        self.fields['doctor'].label_from_instance = lambda obj: f"Dr. {obj.get_full_name() or obj.username}"
