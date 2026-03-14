import logging
import os
import threading
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import undetected_chromedriver as uc
from selenium.common.exceptions import (
    NoSuchElementException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from constants import BASE_URL

logger = logging.getLogger(__name__)


@dataclass
class TempEmail:
    id: str
    sender: str
    subject: str
    time: str


class TempMailClient:
    def __init__(self, base_url: str, timeout: int = 30) -> None:
        self.base_url = base_url
        self.timeout = timeout
        self._lock = threading.RLock()
        self._driver = self._create_driver()
        self._init_page()

    def _create_driver(self) -> uc.Chrome:
        options = uc.ChromeOptions()
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1280,720")

        chrome_bin = os.environ.get("CHROME_BIN")
        chromedriver_path = os.environ.get("CHROMEDRIVER_PATH")

        if chrome_bin:
            options.binary_location = chrome_bin

        return uc.Chrome(
            options=options,
            driver_executable_path=chromedriver_path or None,
            version_main=145,
            headless=True,
            use_subprocess=False,
        )

    def _reset_driver(self) -> None:
        logger.warning("Restarting WebDriver after session error")
        try:
            self._driver.quit()
        except Exception:
            pass
        self._driver = self._create_driver()
        self._init_page()

    def _init_page(self) -> None:
        with self._lock:
            try:
                logger.debug("Opening page: %s", self.base_url)
                self._driver.get(self.base_url)
                WebDriverWait(self._driver, self.timeout).until(
                    lambda drv: self._email_input_ready(drv)
                )
                logger.debug("Page loaded, email: %s", self._read_email_value())
            except TimeoutException as exc:
                try:
                    logger.debug("Page source on timeout: %s", self._driver.page_source[:2000])
                except Exception:
                    pass
                raise RuntimeError("Failed to load tempail page") from exc

    def _email_input_ready(self, drv) -> bool:
        try:
            el = drv.find_element(By.CSS_SELECTOR, "input[readonly]")
            return bool(el.get_attribute("value"))
        except NoSuchElementException:
            return False

    def _read_email_value(self) -> str:
        try:
            el = self._driver.find_element(By.CSS_SELECTOR, "input[readonly]")
            return el.get_attribute("value") or ""
        except NoSuchElementException:
            return ""

    def get_current_email(self, _retry: bool = True) -> str:
        with self._lock:
            try:
                value = self._read_email_value()
                if not value:
                    raise RuntimeError("Email address element not found or empty")
                return value
            except WebDriverException:
                if _retry:
                    self._reset_driver()
                    return self.get_current_email(_retry=False)
                raise

    def refresh_email(self, _retry: bool = True) -> str:
        with self._lock:
            try:
                clicked = False
                for selector in ["a[class*='yoket-link']"]:
                    elements = self._driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        self._driver.execute_script("arguments[0].click();", elements[0])
                        clicked = True
                        break

                if not clicked:
                    self._driver.execute_script("""
                        const labels = ['видалити', 'remove', 'delete'];
                        const links = Array.from(document.querySelectorAll('a,button'));
                        const el = links.find(e =>
                            labels.some(l => (e.innerText || '').toLowerCase().includes(l))
                        );
                        if (el) el.click();
                    """)

                old_email = self.get_current_email()
                WebDriverWait(self._driver, self.timeout).until(
                    lambda drv: self._email_input_ready(drv)
                    and self._read_email_value() != old_email
                )
                return self.get_current_email()
            except (NoSuchElementException, TimeoutException) as exc:
                raise RuntimeError("Failed to refresh email address") from exc
            except WebDriverException:
                if _retry:
                    self._reset_driver()
                    return self.refresh_email(_retry=False)
                raise RuntimeError("Failed to refresh email address: WebDriver error")

    def _get_inbox_rows(self) -> list:
        rows = self._driver.find_elements(By.CSS_SELECTOR, "ul.mailler li[id^='mail_']")
        return rows if rows else []

    def list_emails(self, _retry: bool = True) -> List[TempEmail]:
        with self._lock:
            try:
                time.sleep(2)
                rows = self._get_inbox_rows()

                if not rows:
                    self._driver.refresh()
                    WebDriverWait(self._driver, self.timeout).until(
                        lambda drv: self._email_input_ready(drv)
                    )
                    time.sleep(3)
                    rows = self._get_inbox_rows()

                emails: List[TempEmail] = []
                for idx, row in enumerate(rows):
                    try:
                        sender = row.find_element(By.CSS_SELECTOR, ".gonderen").text.strip()
                    except NoSuchElementException:
                        sender = ""

                    try:
                        time_text = row.find_element(By.CSS_SELECTOR, ".zaman").text.strip()
                    except NoSuchElementException:
                        time_text = ""

                    if not sender:
                        continue

                    emails.append(TempEmail(
                        id=str(idx),
                        sender=sender,
                        subject="",
                        time=time_text,
                    ))

                return emails
            except WebDriverException:
                if _retry:
                    self._reset_driver()
                    return self.list_emails(_retry=False)
                raise RuntimeError("Failed to read inbox (WebDriver error)")

    def get_email_content(self, email_id: str, _retry: bool = True) -> Dict[str, Any]:
        with self._lock:
            try:
                index = int(email_id)
            except ValueError as exc:
                raise ValueError("Invalid email id format") from exc

            try:
                rows = self._get_inbox_rows()
                if index < 0 or index >= len(rows):
                    raise IndexError("Email with this id not found")

                self._driver.execute_script("arguments[0].click();", rows[index])

                WebDriverWait(self._driver, self.timeout).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "div.mail-oku"))
                )

                sender = ""
                timestamp = ""
                body = ""

                try:
                    sender_el = self._driver.find_element(By.CSS_SELECTOR, ".mail-oku-gonderen")
                    sender = sender_el.text.strip()
                except NoSuchElementException:
                    pass

                try:
                    time_el = self._driver.find_element(By.CSS_SELECTOR, ".mail-oku .zaman")
                    timestamp = time_el.text.strip()
                except NoSuchElementException:
                    pass

                try:
                    iframe = self._driver.find_element(By.CSS_SELECTOR, "div.icerik iframe")
                    self._driver.switch_to.frame(iframe)
                    body = self._driver.find_element(By.TAG_NAME, "body").text.strip()
                    self._driver.switch_to.default_content()
                except (NoSuchElementException, WebDriverException):
                    self._driver.switch_to.default_content()

                subject = body.splitlines()[0].strip() if body else ""

                return {
                    "id": email_id,
                    "sender": sender,
                    "subject": subject,
                    "time": timestamp,
                    "body": body,
                }

            except (IndexError, NoSuchElementException, TimeoutException) as exc:
                raise RuntimeError("Failed to retrieve email content") from exc
            except WebDriverException:
                if _retry:
                    self._reset_driver()
                    return self.get_email_content(email_id, _retry=False)
                raise RuntimeError("Failed to retrieve email content: WebDriver error")

    def close(self) -> None:
        with self._lock:
            try:
                self._driver.quit()
            except Exception:
                pass


_shared_client: Optional[TempMailClient] = None
_shared_lock = threading.RLock()


def get_client() -> TempMailClient:
    global _shared_client
    with _shared_lock:
        if _shared_client is None:
            _shared_client = TempMailClient(BASE_URL)
        return _shared_client