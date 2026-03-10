import threading
import time
import random
from .models import MedicalRecord, AuditLog

def process_record_ai(record_id):
    """
    Simulates intensive AI medical image processing in a background thread.
    Updates the record status and result upon completion.
    """
    def run():
        try:
            # Simulate processing time
            time.sleep(random.randint(5, 12))
            
            record = MedicalRecord.objects.get(id=record_id)
            
            # Simulated AI logic based on title or random
            insights = [
                "AI analysis detected normal tissue density. No immediate concerns.",
                "AI suggests slight inflammation in the primary region. Clinical correlation recommended.",
                "Analysis complete: Symmetrically balanced structures. Overall status: Stable.",
                "AI processing identified minor calcification. Suggested follow-up: 6 months."
            ]
            
            record.ai_analysis_status = "Completed"
            record.ai_result = random.choice(insights)
            record.save()
            
            # Log completion
            AuditLog.objects.create(
                action='AI_PROCESS', 
                details=f"AI background analysis completed for record ID: {record_id}"
            )
        except Exception as e:
            try:
                record = MedicalRecord.objects.get(id=record_id)
                record.ai_analysis_status = f"Error: {str(e)}"
                record.save()
            except:
                pass

    thread = threading.Thread(target=run)
    thread.setDaemon(True) # Ensure it doesn't block server shutdown
    thread.start()
