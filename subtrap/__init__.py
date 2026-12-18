"""subtrap: find the subscriptions hiding in your bank statement. Runs 100% locally."""
__version__ = "0.2.0"
from .detect import detect, Subscription  # noqa: F401
from .io import load_csv, load_ofx  # noqa: F401
