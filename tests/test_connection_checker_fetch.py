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


 def test_librarian_staging_keeps_transfer_transferring_until_matrix_registration(self):
  body=b"scanner-reviewed source bytes"
  class Response:
   status=200
   def __init__(self): self.read_count=0
   def getheader(self,name):
    return {"Content-Type":"text/plain","Content-Length":str(len(body))}.get(name)
   def read(self,size):
    self.read_count+=1
    return body if self.read_count==1 else b""
  class Connection:
   def close(self): pass
  class Database:
   def __init__(self): self.calls=[]
   def __enter__(self): return self
   def __exit__(self,*args): return False
   def execute(self,query,args=()): self.calls.append((query,args))
  response=Response(); db=Database()
  with patch.object(fetch,"require_malware_scanner",return_value={"ready":True}), \
       patch.object(fetch.store,"status",return_value={"transfers":[{"transfer_id":"t-1","status":"requested","url":"https://example.org/source"}]}), \
       patch.object(fetch.store,"update_transfer") as transition, \
       patch.object(fetch,"_one",return_value=(Connection(),response,"example.org")), \
       patch.object(fetch.database,"connection",return_value=db):
   result=fetch.fetch_to_librarian_staging("s-1","t-1","greenco-librarian")
  self.assertEqual(result["content"],body)
  self.assertEqual(result["status"],"quarantined_pending_librarian_review")
  self.assertEqual(len(transition.call_args_list),1)
  self.assertEqual(transition.call_args.args[3],"start")
  self.assertTrue(any("INSERT INTO connection_checker_quarantine" in q for q,_ in db.calls))

if __name__=="__main__": unittest.main()
