"""
apps/recruitment/models.py
ATS pipeline: job postings → applications → ARIA screening → stages.
"""

from django.db import models
from shared.models import TimestampedModel


class Job(TimestampedModel):
    """Open job posting. HR creates these; ARIA uses them to rank candidates."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        OPEN = "open", "Open for applications"
        CLOSED = "closed", "Closed"
        ON_HOLD = "on_hold", "On Hold"

    class ContractType(models.TextChoices):
        PERMANENT = "permanent", "Permanent"
        FIXED_TERM = "fixed_term", "Fixed Term"
        FREELANCE = "freelance", "Freelance / ZZP"
        INTERN = "intern", "Intern"

    title = models.CharField(max_length=200)
    department = models.ForeignKey(
        "employees.Department", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="jobs"
    )
    hiring_manager = models.ForeignKey(
        "employees.Employee", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="managed_jobs"
    )
    contract_type = models.CharField(max_length=20, choices=ContractType.choices, default=ContractType.PERMANENT)
    location = models.CharField(max_length=100, blank=True)
    salary_min = models.IntegerField(null=True, blank=True)
    salary_max = models.IntegerField(null=True, blank=True)

    # Content fed to ARIA for matching
    description = models.TextField()
    requirements = models.TextField()
    nice_to_haves = models.TextField(blank=True)
    required_skills = models.JSONField(default=list)
    required_experience_years = models.IntegerField(default=0)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    target_hire_date = models.DateField(null=True, blank=True)
    headcount = models.IntegerField(default=1)

    class Meta:
        db_table = "jobs"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.status})"


class Application(TimestampedModel):
    """
    Candidate application. ARIA processes these on CV upload.
    Pipeline: applied → screening → interview → offer → hired / rejected
    """

    class Stage(models.TextChoices):
        APPLIED = "applied", "Applied"
        SCREENING = "screening", "CV Screening (ARIA)"
        INTERVIEW = "interview", "Interview"
        ASSESSMENT = "assessment", "Assessment"
        OFFER = "offer", "Offer Stage"
        HIRED = "hired", "Hired"
        REJECTED = "rejected", "Rejected"
        WITHDRAWN = "withdrawn", "Withdrawn"

    class Source(models.TextChoices):
        DIRECT = "direct", "Direct application"
        LINKEDIN = "linkedin", "LinkedIn"
        REFERRAL = "referral", "Internal referral"
        AGENCY = "agency", "Recruitment agency"
        OTHER = "other", "Other"

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")

    candidate_name = models.CharField(max_length=200)
    candidate_email = models.EmailField()
    candidate_phone = models.CharField(max_length=30, blank=True)
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.DIRECT)
    referral_employee = models.ForeignKey(
        "employees.Employee", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="referrals"
    )

    # CV stored in Supabase Storage bucket 'cv-uploads'
    cv_storage_path = models.CharField(max_length=500, blank=True)
    cv_text = models.TextField(blank=True)   # pre-extracted text sent to ARIA
    cv_uploaded_at = models.DateTimeField(null=True, blank=True)

    stage = models.CharField(max_length=20, choices=Stage.choices, default=Stage.APPLIED)
    recruiter_notes = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)

    # ARIA output
    aria_score = models.IntegerField(null=True, blank=True)
    aria_result = models.JSONField(null=True, blank=True)
    aria_briefing = models.TextField(blank=True)
    aria_recommended_stage = models.CharField(max_length=20, blank=True)

    interview_date = models.DateTimeField(null=True, blank=True)
    interviewer = models.ForeignKey(
        "employees.Employee", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="interviewed_applications"
    )

    class Meta:
        db_table = "applications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["job", "stage"]),
            models.Index(fields=["candidate_email"]),
        ]

    def __str__(self):
        return f"{self.candidate_name} → {self.job.title} ({self.stage})"
