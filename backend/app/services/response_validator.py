"""Response validator — thin wrapper for use in routes."""
from app.safety.evidence_checker import evidence_checker

response_validator = evidence_checker
