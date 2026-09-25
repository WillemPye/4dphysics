"""
File to subclass BaseHttpRequesthandlerand overide its
send response only method.
Specifically:
    self._headers_buffer.append(("%s %d %s\r\n" %
        (self.protocol_version, code, message)).encode(
        latin-1', 'strict'))
-->
    self._headers_buffer.insert(0, ("%s %d %s\r\n" %
        (self.protocol_version, code, message)).encode(
        latin-1', 'strict'))

This Forces the response line to be at the top of the headers buffer,
even if other headers are added before the response line.
"""

from http.server import BaseHTTPRequestHandler

class UpgradedBaseHTTPRequestHandler(BaseHTTPRequestHandler):

    def send_response_only(self, code, message=None):
        """Send the response header only."""
        if self.request_version != 'HTTP/0.9':
            if message is None:
                if code in self.responses:
                    message = self.responses[code][0]
                else:
                    message = ''
            if not hasattr(self, '_headers_buffer'):
                self._headers_buffer = []
            self._headers_buffer.insert(0, ("%s %d %s\r\n" %
                    (self.protocol_version, code, message)).encode(
                        'latin-1', 'strict'))
