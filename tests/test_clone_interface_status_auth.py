import unittest
from unittest.mock import Mock, patch

import app


class CloneInterfaceStatusAuthTests(unittest.TestCase):
    def make_handler(self, *, https=True, token=False):
        handler = app.Handler.__new__(app.Handler)
        handler.path = "/api/clone-interface/status"
        handler.secure_transport_request = Mock(return_value=https)
        handler.clone_interface_token_authorized = Mock(return_value=token)
        handler.json_response = Mock()
        return handler

    @patch("app.is_clone_deployment", return_value=True)
    @patch("greenco_clone_control.coordination_route_allowed", return_value=True)
    def test_status_route_rejects_non_https_requests(self, _scope, _clone):
        handler = self.make_handler(https=False, token=False)

        app.Handler.do_GET(handler)

        handler.json_response.assert_called_once_with(403, {"error": "HTTPS is required"})
        handler.clone_interface_token_authorized.assert_not_called()

    @patch("app.is_clone_deployment", return_value=True)
    @patch("greenco_clone_control.coordination_route_allowed", return_value=True)
    def test_status_route_requires_clone_bearer_token(self, _scope, _clone):
        handler = self.make_handler(https=True, token=False)

        app.Handler.do_GET(handler)

        handler.json_response.assert_called_once_with(
            401, {"error": "Clone bearer token authentication required"}
        )
        handler.clone_interface_token_authorized.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
