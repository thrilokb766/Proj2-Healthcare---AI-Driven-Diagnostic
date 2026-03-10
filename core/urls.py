from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/patient/', views.patient_dashboard, name='patient_dashboard'),
    path('dashboard/doctor/', views.doctor_dashboard, name='doctor_dashboard'),
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),

    path('record/<int:record_id>/diagnose/', views.update_diagnosis, name='update_diagnosis'),
    path('record/<int:record_id>/view/', views.view_record_log, name='view_record_log'),
    path('record/<int:record_id>/delete/', views.delete_record, name='delete_record'),

    path('appointment/<int:appt_id>/status/', views.update_appointment_status, name='update_appointment_status'),

    path('upload/', views.upload_record, name='upload_record'),
    path('book/', views.book_appointment, name='book_appointment'),
    path('change-role/<int:user_id>/<str:role>/', views.change_role, name='change_role'),
    path('admin-schedule/', views.admin_create_appointment, name='admin_schedule'),
    # 🔥 ADD THESE 3 LINES (VERY IMPORTANT)
    path('activate-user/<int:user_id>/', views.activate_user, name='activate_user'),
    path('deactivate-user/<int:user_id>/', views.deactivate_user, name='deactivate_user'),
    path('delete-user/<int:user_id>/', views.delete_user, name='delete_user'),
]