from guardrails.settings import settings as _guardrails_settings

# Must run before any other guardrails/guardrails_ai import in this package,
# to suppress the hub telemetry exporter (no network route to it in this
# environment; it otherwise retries and logs noisy warnings on every call).
_guardrails_settings.rc.enable_metrics = False
