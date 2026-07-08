import logging

import jdatetime
import requests
from django.conf import settings
from datetime import datetime, date

logger = logging.getLogger(__name__)


def to_shamsi_str(dt=None):
    """
    Convert a Gregorian date/datetime to Shamsi string.
    Format expected by HIS API: YYYY/MM/DD HH:MM:SS
    If dt is None, returns earliest possible date: 1300/01/01 00:00:00
    """
    if dt is None:
        return "1300/01/01 00:00:00"

    if isinstance(dt, datetime):
        jdt = jdatetime.datetime.fromgregorian(datetime=dt)
        return jdt.strftime("%Y/%m/%d %H:%M:%S")

    if isinstance(dt, date):
        jdt = jdatetime.date.fromgregorian(date=dt)
        return f"{jdt.strftime('%Y/%m/%d')} 00:00:00"

    # If already a string, return as-is
    return str(dt)

HIS_BASE_URL = getattr(settings, "HIS_API_BASE_URL", "http://80.191.41.113:8087")
HIS_TIMEOUT = getattr(settings, "HIS_API_TIMEOUT", 30)


class HISApiClient:
    """HTTP client for the external HIS (Hospital Information System) API."""

    def __init__(self):
        self.base_url = HIS_BASE_URL
        self.token = None

    def generate_token(self):
        """POST /sync-by-his/generate-token — get auth token"""
        try:
            resp = requests.post(
                f"{self.base_url}/sync-by-his/generate-token",
                timeout=HIS_TIMEOUT,
            )
            resp.raise_for_status()
            self.token = resp.text.strip().strip('"')
            logger.info(f"HIS token generated: {self.token[:20]}...")
            return self.token
        except requests.RequestException as e:
            logger.error(f"HIS generate_token failed: {e}")
            return None

    def validate_token(self, token):
        """POST /sync-by-his/validate-token"""
        try:
            resp = requests.post(
                f"{self.base_url}/sync-by-his/validate-token",
                json={"token": token},
                timeout=HIS_TIMEOUT,
            )
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as e:
            logger.error(f"HIS validate_token failed: {e}")
            return False

    def get_reception_list(self, national_id, last_sync_date=None):
        """POST /sync-by-his/reception-list-by-national-id"""
        if not self.token:
            self.generate_token()
        if not self.token:
            return False

        if last_sync_date is None:
            shamsi_str = to_shamsi_str(None)
        elif isinstance(last_sync_date, (datetime, date)):
            shamsi_str = to_shamsi_str(last_sync_date)
        else:
            shamsi_str = last_sync_date

        payload = {
            "nationalId": national_id,
            "lastSyncDate": "1300/01/01",
        }
        try:
            resp = requests.post(
                f"{self.base_url}/sync-by-his/reception-list-by-national-id",
                json=payload,
                timeout=HIS_TIMEOUT,
            )
            resp.raise_for_status()
            logger.info(f"HIS reception sync for {national_id}: {resp.text}")
            return True
        except requests.RequestException as e:
            logger.error(f"HIS reception_list failed for {national_id}: {e}")
            return False

    def get_marcopacs_list(self, national_id, last_sync_date=None):
        """POST /sync-by-his/marcopacs-list-by-national-id"""
        if not self.token:
            self.generate_token()
        if not self.token:
            return False

        if last_sync_date is None:
            shamsi_str = to_shamsi_str(None)
        elif isinstance(last_sync_date, (datetime, date)):
            shamsi_str = to_shamsi_str(last_sync_date)
        else:
            shamsi_str = last_sync_date

        payload = {
            "nationalId": national_id,
            "lastSyncDate": shamsi_str,
        }
        try:
            resp = requests.post(
                f"{self.base_url}/sync-by-his/marcopacs-list-by-national-id",
                json=payload,
                timeout=HIS_TIMEOUT,
            )
            resp.raise_for_status()
            logger.info(f"HIS marcopacs sync for {national_id}: {resp.text}")
            return True
        except requests.RequestException as e:
            logger.error(f"HIS marcopacs_list failed for {national_id}: {e}")
            return False

    def sync_all_for_patient(self, national_id, last_sync_date=None):
        """
        national_id: str — 10 digit national ID
        last_sync_date: datetime or date object (Gregorian) — will be converted to Shamsi
                         If None, syncs from beginning (1300/01/01)
        """
        results = {
            "token": False,
            "reception": False,
            "marcopacs": False,
        }

        token = self.generate_token()
        if not token:
            return results
        results["token"] = True

        shamsi_date = to_shamsi_str(last_sync_date)

        results["reception"] = self.get_reception_list(national_id, shamsi_date)
        # results["marcopacs"] = self.get_marcopacs_list(national_id, shamsi_date)

        return results
