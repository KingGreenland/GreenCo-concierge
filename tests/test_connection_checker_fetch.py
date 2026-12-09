import unittest
from unittest.mock import patch
import connection_checker_fetch as fetch

class FetchSafetyTests(unittest.TestCase):
 def test_rejects_non_public_dns_answer(self):
  with patch.object(fetch.socket,"getaddrinfo",return_value=[(2,1,6,"",("127.0.0.1",443))]):
   with self.assertRaises(fetch.FetchError): fetch._resolve_public("example.org",443)
 def test_rejects_empty_dns_answer(self):
  with patch.object(fetch.socket,"getaddrinfo",return_value=[]):
   with self.assertRaises(fetch.FetchError): fetch._resolve_public("example.org",443)
 def test_rejects_bad_source_url(self):
  with self.assertRaises(Exception): fetch._one("http://example.org")
 def test_pinned_connection_connects_to_ip_not_second_dns_lookup(self):
  c=fetch._PinnedHTTPSConnection("example.org","93.184.216.34",443,1,fetch.ssl.create_default_context())
  self.assertEqual(c._pinned_ip,"93.184.216.34")
  self.assertEqual(c.host,"example.org")

if __name__=="__main__": unittest.main()
