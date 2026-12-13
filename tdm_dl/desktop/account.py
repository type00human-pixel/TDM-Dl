"""Account lifecycle for the local music interface without exposing OAuth tokens."""

from __future__ import annotations

from datetime import UTC, datetime
from time import time
from typing import TYPE_CHECKING, Any

from PySide6 import QtCore, QtGui
from tidalapi.session import Config, Session

from tdm_dl.constants import QueueDownloadStatus
from tdm_dl.logger import logger_gui
from tdm_dl.model.cfg import Token

if TYPE_CHECKING:
    from tdm_dl.gui import MainWindow


class DesktopAccount(QtCore.QObject):
    """Restore, sign in, and sign out while keeping network calls off the GUI thread."""

    finished = QtCore.Signal(bool, str)
    link_ready = QtCore.Signal(object)

    def __init__(self, controller: MainWindow) -> None:
        """Initialize account state.

        Args:
            controller (MainWindow): Existing download controller.
        """
        super().__init__(controller)
        self._controller: MainWindow = controller
        self.logged_in: bool = False
        self.busy: bool = False
        self.error: str = ""
        self._link: Any = None
        self._link_url: str = ""
        self._expires_at: float = 0.0
        self.finished.connect(self._finish)
        self.link_ready.connect(self._show_link)

    def snapshot(self) -> dict[str, Any]:
        """Return display-only account state.

        Returns:
            dict[str, Any]: Login state and display name, never authentication tokens.
        """
        user: Any = self._controller.tidal.session.user if self.logged_in else None
        display_name: str = ""
        if user is not None:
            display_name = getattr(user, "first_name", None) or getattr(user, "username", None) or "TIDAL account"
        return {
            "logged_in": self.logged_in,
            "busy": self.busy,
            "name": display_name,
            "error": self.error,
            "login_url": self._link_url,
            "expires_at": self._expires_at,
        }

    def restore(self) -> None:
        """Restore the saved OAuth session in a background worker."""
        if self.busy:
            return
        self.busy = True
        self._controller.thread_it(self._restore)

    def _restore(self) -> None:
        """Try existing saved credentials without opening a modal login dialog."""
        try:
            tidal: Any = self._controller.tidal
            tidal.is_pkce = False
            token: Token = tidal.data
            if not (tidal.token_from_storage and token.token_type and token.access_token):
                self.finished.emit(False, "Sign in to connect your TIDAL account.")
                return

            expiry: datetime | None = datetime.fromtimestamp(token.expiry_time) if token.expiry_time else None
            # Keep saved credentials on transient server/network failures.
            result: bool = tidal.session.load_oauth_session(
                token.token_type,
                token.access_token,
                token.refresh_token,
                expiry,
                is_pkce=False,
            )
            # tidalapi only refreshes automatically for a specific error message.
            if (
                not result
                and token.refresh_token
                and expiry is not None
                and expiry <= datetime.now(UTC).replace(tzinfo=None)
                and tidal.session.access_token == token.access_token
                and tidal.session.token_refresh(token.refresh_token)
            ):
                result = tidal.session.load_oauth_session(
                    tidal.session.token_type,
                    tidal.session.access_token,
                    tidal.session.refresh_token,
                    tidal.session.expiry_time,
                    is_pkce=False,
                )
            if result:
                tidal.token_persist()
            self.finished.emit(result, "" if result else "Sign in to connect your TIDAL account.")
        except Exception:
            # Provider failures are contained at the authentication boundary.
            logger_gui.exception("Could not restore the saved TIDAL session.")
            self.finished.emit(False, "Could not restore your session. Please sign in again.")

    def login(self) -> None:
        """Begin device-link login without collecting a password in the app."""
        if self.busy or self.logged_in:
            return
        self.busy = True
        self.error = ""
        self._link = None
        self._link_url = ""
        self._expires_at = 0.0
        self._controller.thread_it(self._fetch_link)

    def _fetch_link(self) -> None:
        """Request a device login link off the GUI thread."""
        try:
            self._controller.tidal.is_pkce = False
            self.link_ready.emit(self._controller.tidal.session.get_link_login())
        except Exception:
            logger_gui.exception("Could not create a TIDAL device login link.")
            self.finished.emit(False, "Could not start sign-in. Check your connection and try again.")

    @QtCore.Slot(object)
    def _show_link(self, link: Any) -> None:
        """Expose a verification link for the main-window sign-in panel.

        Args:
            link (Any): Device-link response kept privately in Python.
        """
        url: QtCore.QUrl = QtCore.QUrl(str(link.verification_uri_complete))
        if not url.scheme():
            url = QtCore.QUrl("https://" + str(link.verification_uri_complete))
        if url.scheme() != "https" or not (url.host() == "tidal.com" or url.host().endswith(".tidal.com")):
            self._finish(False, "TIDAL returned an invalid sign-in link. Please try again.")
            return
        self._link = link
        self._link_url = url.toString()
        self._expires_at = time() + int(getattr(link, "expires_in", 0))
        self.busy = False

    def open_link(self) -> None:
        """Open the validated TIDAL authorization page in the system browser."""
        if self._link_url and time() < self._expires_at:
            QtGui.QDesktopServices.openUrl(QtCore.QUrl(self._link_url))

    def verify(self) -> None:
        """Check browser authorization without blocking the main window."""
        if self.busy or self._link is None:
            return
        if time() >= self._expires_at:
            self.cancel()
            self.error = "This sign-in link has expired. Start sign-in again."
            return
        self.busy = True
        self.error = ""
        self._controller.thread_it(self._complete_login, self._link)

    def cancel(self) -> None:
        """Discard a pending link when no authentication worker is running."""
        if self.busy:
            return
        self._link = None
        self._link_url = ""
        self._expires_at = 0.0
        self.error = "Sign-in cancelled. You can start again whenever you are ready."

    def _complete_login(self, link: Any) -> None:
        """Complete device-link login in a background worker.

        Args:
            link (Any): Device-link request confirmed by the user.
        """
        try:
            self._controller.tidal.session.process_link_login(link, until_expiry=False)
            result: bool = self._controller.tidal.login_finalize()
            self._controller.tidal.token_from_storage = result
            self.finished.emit(result, "" if result else "Sign-in is not complete yet. Please try again.")
        except Exception:
            logger_gui.exception("TIDAL device sign-in could not be completed.")
            self.finished.emit(False, "Could not finish sign-in. Please try again.")

    @QtCore.Slot(bool, str)
    def _finish(self, result: bool, error: str) -> None:
        """Apply account state after a worker completes.

        Args:
            result (bool): Whether authentication succeeded.
            error (str): Safe explanation to display.
        """
        self.logged_in = result
        self.busy = False
        self.error = error
        if result:
            self._link = None
            self._link_url = ""
            self._expires_at = 0.0
            self._controller.tidal.settings_apply()
            self._controller.dl.session = self._controller.tidal.session

    def can_logout(self) -> bool:
        """Check that changing sessions cannot interrupt queued or active downloads.

        Returns:
            bool: True when no active or queued download requires this session.
        """
        controller: MainWindow = self._controller
        if self.busy or controller.active_downloads:
            return False
        tree: Any = controller.tr_queue_download
        return all(
            tree.topLevelItem(index).text(0) not in (QueueDownloadStatus.Waiting, QueueDownloadStatus.Downloading)
            for index in range(tree.topLevelItemCount())
        )

    def logout(self) -> bool:
        """Forget saved credentials and replace the API session without closing the app.

        Returns:
            bool: False if downloads must be finished or removed first.

        Raises:
            OSError: If saved credentials cannot be removed.
        """
        if not self.can_logout():
            return False
        tidal: Any = self._controller.tidal
        new_session: Session = Session(Config(item_limit=10000))
        tidal.logout()
        tidal.session = new_session
        tidal.data = Token()
        self._controller.dl.session = tidal.session
        self._controller.on_queue_download_clear_all()
        self.logged_in = False
        self.error = ""
        return True
