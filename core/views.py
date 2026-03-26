from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from .models import Profile, MedicalRecord, Appointment, AuditLog
from .forms import UserRegistrationForm, MedicalRecordForm, AppointmentForm
from .tasks import process_record_ai

# ================= HOME =================
def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'core/home.html')


# ================= REGISTER =================
def register_view(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()

            Profile.objects.create(
                user=user,
                is_doctor=form.cleaned_data['is_doctor'],
                is_admin=form.cleaned_data['is_admin']
            )

            AuditLog.objects.create(
                user=user,
                action='REGISTER',
                details=f"User registered with roles: Doctor={user.profile.is_doctor}, Admin={user.profile.is_admin}"
            )

            login(request, user)
            return redirect('dashboard')
    else:
        form = UserRegistrationForm()

    return render(request, 'core/register.html', {'form': form})


# ================= LOGIN =================
def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)

            AuditLog.objects.create(
                user=user,
                action='LOGIN',
                details="User logged in successfully"
            )

            return redirect('dashboard')
    else:
        form = AuthenticationForm()

    return render(request, 'core/login.html', {'form': form})


# ================= LOGOUT =================
def logout_view(request):
    if request.user.is_authenticated:
        AuditLog.objects.create(
            user=request.user,
            action='LOGOUT',
            details="User logged out"
        )
    logout(request)
    return redirect('home')


# ================= ROLE REDIRECT =================
@login_required
def dashboard(request):
    profile = getattr(request.user, 'profile', None)

    if not profile:
        return redirect('home')

    # 🔥 STRICT ROLE CHECK (FINAL FIX)
    if profile.is_admin == True and profile.is_doctor == False:
        return redirect('admin_dashboard')

    elif profile.is_doctor == True and profile.is_admin == False:
        return redirect('doctor_dashboard')

    else:
        return redirect('patient_dashboard')

# ================= PATIENT =================
@login_required
def patient_dashboard(request):
    records = MedicalRecord.objects.filter(patient=request.user)
    appointments = Appointment.objects.filter(patient=request.user)

    return render(request, 'core/patient_dashboard.html', {
        'records': records,
        'appointments': appointments
    })


# ================= DOCTOR =================
@login_required
def doctor_dashboard(request):
    query = request.GET.get('q')
    records = MedicalRecord.objects.all()

    if query:
        records = records.filter(patient__username__icontains=query) | records.filter(title__icontains=query)

    appointments = Appointment.objects.filter(doctor=request.user)

    return render(request, 'core/doctor_dashboard.html', {
        'records': records,
        'appointments': appointments,
        'q': query
    })


# ================= UPLOAD =================
@login_required
def upload_record(request):
    if request.method == 'POST':
        form = MedicalRecordForm(request.POST, request.FILES)

        if form.is_valid():
            record = form.save(commit=False)
            record.patient = request.user
            record.save()

            AuditLog.objects.create(
                user=request.user,
                action='UPLOAD',
                details=f"Medical record '{record.title}' uploaded (ID: {record.id})"
            )

            process_record_ai(record.id)

            return redirect('dashboard')
    else:
        form = MedicalRecordForm()

    return render(request, 'core/upload.html', {'form': form})


# ================= APPOINTMENT =================
@login_required
def book_appointment(request):
    if request.method == 'POST':
        form = AppointmentForm(request.POST)

        if form.is_valid():
            appt = form.save(commit=False)
            appt.patient = request.user
            appt.save()

            AuditLog.objects.create(
                user=request.user,
                action='APPOINTMENT',
                details=f"Appointment booked with Dr. {appt.doctor.username} on {appt.date}"
            )

            return redirect('dashboard')
    else:
        form = AppointmentForm()

    return render(request, 'core/book.html', {'form': form})


# ================= ADMIN DASHBOARD =================
@login_required
def admin_dashboard(request):
    if not request.user.profile.is_admin:
        return redirect('dashboard')

    query = request.GET.get('q')
    logs = AuditLog.objects.all().order_by('-timestamp')

    if query:
        logs = logs.filter(details__icontains=query) | logs.filter(action__icontains=query)

    total_users = User.objects.count()
    total_records = MedicalRecord.objects.count()
    total_appts = Appointment.objects.count()

    users = User.objects.all()  # ✅ IMPORTANT

    return render(request, 'core/admin_dashboard.html', {
        'logs': logs[:50],
        'total_users': total_users,
        'total_records': total_records,
        'total_appts': total_appts,
        'users': users,  # ✅ IMPORTANT
        'q': query
    })


# ================= USER MANAGEMENT =================
@login_required
def activate_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.is_active = True
    user.save()

    AuditLog.objects.create(
        user=request.user,
        action='ACTIVATE',
        details=f"Activated user {user.username}"
    )

    return redirect('admin_dashboard')


@login_required
def deactivate_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.is_active = False
    user.save()

    AuditLog.objects.create(
        user=request.user,
        action='DEACTIVATE',
        details=f"Deactivated user {user.username}"
    )

    return redirect('admin_dashboard')


@login_required
def delete_user(request, user_id):
    user = get_object_or_404(User, id=user_id)

    AuditLog.objects.create(
        user=request.user,
        action='DELETE',
        details=f"Deleted user {user.username}"
    )

    user.delete()

    return redirect('admin_dashboard')


# ================= DOCTOR ACTIONS =================
@login_required
def update_diagnosis(request, record_id):
    if not request.user.profile.is_doctor:
        return redirect('dashboard')

    record = get_object_or_404(MedicalRecord, id=record_id)

    if request.method == 'POST':
        record.diagnosis = request.POST.get('diagnosis')
        record.doctor_comments = request.POST.get('comments')
        record.save()

        AuditLog.objects.create(
            user=request.user,
            action='DIAGNOSE',
            details=f"Diagnosis added for '{record.title}'"
        )

    return redirect('doctor_dashboard')


@login_required
def update_appointment_status(request, appt_id):
    if not request.user.profile.is_doctor:
        return redirect('dashboard')

    appt = get_object_or_404(Appointment, id=appt_id, doctor=request.user)

    if request.method == 'POST':
        appt.status = request.POST.get('status')
        appt.save()

        AuditLog.objects.create(
            user=request.user,
            action='APPOINTMENT',
            details=f"Appointment {appt.id} updated to {appt.status}"
        )

    return redirect('doctor_dashboard')


# ================= DELETE RECORD =================
@login_required
def delete_record(request, record_id):
    record = get_object_or_404(MedicalRecord, id=record_id)

    if request.user == record.patient or request.user.profile.is_admin:
        title = record.title
        patient_name = record.patient.username
        record.delete()

        AuditLog.objects.create(
            user=request.user,
            action='DELETE',
            details=f"Medical record '{title}' deleted"
        )

    return redirect('dashboard')


# ================= VIEW FILE =================
@login_required
def view_record_log(request, record_id):
    record = get_object_or_404(MedicalRecord, id=record_id)

    AuditLog.objects.create(
        user=request.user,
        action='VIEW',
        details=f"Viewed record '{record.title}'"
    )

    return redirect(record.file.url)
# ================= ROLE MANAGEMENT =================
@login_required
def change_role(request, user_id, role):
    user = get_object_or_404(User, id=user_id)
    profile = user.profile

    profile.is_admin = False
    profile.is_doctor = False

    if role == 'admin':
        profile.is_admin = True
    elif role == 'doctor':
        profile.is_doctor = True

    profile.save()

    AuditLog.objects.create(
        user=request.user,
        action='ROLE_CHANGE',
        details=f"Changed role of {user.username} to {role}"
    )

    return redirect('admin_dashboard')


# ================= ADMIN SCHEDULE =================
@login_required
def admin_create_appointment(request):
    if not request.user.profile.is_admin:
        return redirect('dashboard')

    if request.method == 'POST':
        patient_id = request.POST.get('patient')
        doctor_id = request.POST.get('doctor')
        date = request.POST.get('date')

        # ✅ VALIDATION
        if not patient_id or not doctor_id or not date:
            return redirect('admin_schedule')

        try:
            patient = User.objects.get(id=patient_id)
            doctor = User.objects.get(id=doctor_id)
        except User.DoesNotExist:
            return redirect('admin_schedule')

        Appointment.objects.create(
            patient=patient,
            doctor=doctor,
            date=date,
            status='Scheduled'
        )

        AuditLog.objects.create(
            user=request.user,
            action='APPOINTMENT',
            details=f"Admin scheduled appointment: {patient.username} with Dr. {doctor.username}"
        )

        return redirect('admin_dashboard')

    users = User.objects.all()

    return render(request, 'core/admin_schedule.html', {
        'users': users
    })
# Week 3: Medical records and appointment logic implementation