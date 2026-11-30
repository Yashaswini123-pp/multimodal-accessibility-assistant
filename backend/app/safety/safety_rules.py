"""
Safety rules configuration and constants.
"""

# Minimum acceptable confidence for a detection to be reported to the user
MIN_REPORTABLE_CONFIDENCE = 0.40

# Minimum OCR confidence for text to be treated as confirmed (extracted_text field)
OCR_HIGH_CONFIDENCE = 0.60

# Minimum OCR confidence for text to be reported at all (low_confidence_text field)
OCR_LOW_CONFIDENCE = 0.30

# Hours after which a spatial memory observation is considered stale
MEMORY_STALE_HOURS = 24

# Whether to block navigation-instruction claims by default
BLOCK_UNVERIFIED_NAVIGATION = True

# Whether to block exact distance claims without depth sensor data
BLOCK_UNVERIFIED_DISTANCES = True
