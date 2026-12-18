import sys
import os
import time
import json
from http import cookies
from http.server import HTTPServer
from importlib import import_module
from urllib import parse
from requests_toolbelt.multipart import decoder


#Local imports
from server_modules.session_manager import SessionManager
from server_modules.base_handler_upgrade import UpgradedBaseHTTPRequestHandler
from server_modules.python_markup import Markup

from server_modules.server_tools import get_extension
from server_modules.server_tools import extract_quote
from server_modules.server_tools import get_doctype
from server_modules.server_tools import parse_reroute_doc

def get_cookies(cookie_str):
    _cookies = cookies.SimpleCookie()
    dict_cookies = cookie_str.split("; ")
    for item in dict_cookies:
        k, v = item.split("=", 1)
        _cookies[k] = v
    return _cookies

def reroute(path, Handler):

    route_map = {
    "python": serve_python,
    "html": serve_html,
    "css": serve_css,
    }
    
    max_tags_to_check = None #Default value None checks all tags
    doctype = get_doctype(path, max_iter=max_tags_to_check)
    
    if type(doctype) is FileNotFoundError:
        #Unable to open file at path or no file at path
        return None, doctype
    elif doctype == "no_tag":
        return None, "Doctype tag not found"
    elif doctype == "bad_tag":
        return None, "Doctype tag found but unable to identify doctype"
    
    elif doctype == "html":
        #Normal html doc
        service = serve_html
        target = path
        print("Reroute found html")
    
    elif doctype == "reroute":
        #Reroute doc, parse doc for service and target
        max_tags_to_check = 5
        service, target = parse_reroute_doc(path, max_iter=max_tags_to_check)
        
        if type(service) is FileNotFoundError:
            return None, service
        elif service == "missing_tag":
            return None, "Service or target tag not found in reroute doc"
        elif service == "bad tag":
            return None,"Service or target tag unable to be parsed in reroute doc"
        
        service = route_map.get(service)
        
        if service is None:
            return None, "Service not recognised"
        
    return service, target


def serve_html(path, Handler, params=None):
    try:
        doctype = get_doctype(path)
        if doctype == "html-dynamic":
            mk = Markup(path, Handler)
            html_doc = mk.run()
        else:
            with open(path, "r") as f:
                html_doc = f.read()
            Handler.send_header("last-modified", Handler.date_time_string(os.path.getmtime(path)))
        print(f"Doctype: [{doctype}]")
        Handler.send_response(200)
        Handler.send_header("content-type", "text/html")
        Handler.send_header("content-length", len(html_doc))
        Handler.end_headers()
        html_doc = html_doc.encode("utf-8")
        Handler.wfile.write(html_doc)
    
    except FileNotFoundError as e:
        Handler.file_not_found(e)

def serve_css(path, Handler, params=None):
    try:
        with open(path, "r") as f:
            css_doc = f.read()
        Handler.send_response(200)
        Handler.send_header("content-type", "text/css")
        Handler.send_header("content-length", len(css_doc))
        Handler.send_header("last-modified", Handler.date_time_string(os.path.getmtime(path)))
        Handler.end_headers()
        css_doc = css_doc.encode("utf-8")
        Handler.wfile.write(css_doc)

    except FileNotFoundError as e:
        Handler.file_not_found(e)

def serve_image(path, ext, handler, params=None):
    if "API_9" in path:
        path = path.replace("API_9", "../API_9")
    elif "API_8" in path:
        path = path.replace("API_8", "../API_8")
    extToMimeTypeMap = {
        ".svg": "image/svg+xml",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }
    try:
        mimetype = extToMimeTypeMap[ext]
        with open(path, "rb") as f:
            img = f.read()
        handler.send_response(200)
        handler.send_header("content-type", mimetype)
        handler.send_header("content-length", len(img))
        handler.send_header("last-modified", handler.date_time_string(os.path.getmtime(path)))
        handler.send_header("cache-control", "max-age=31536000, immutable")
        handler.end_headers()
        handler.wfile.write(img)
    except IndexError:
        handler.send_error(400, "Image type not supported.")
    except FileNotFoundError as e:
        handler.file_not_found(e)
        
def serve_code(path, ext, handler, params=None):
    extToMimeTypeMap_code = {
        ".js": ("application/javascript", "max-age=30000, must-revalidate"),
        ".wasm": ("application/wasm", "max-age=31536000, immutable"),
    }
    try:
        mimetype, cache_control = extToMimeTypeMap_code[ext]
        with open(path, "rb") as f:
            code = f.read()
        handler.send_response(200)
        handler.send_header("content-type", mimetype)
        handler.send_header("content-length", len(code))
        handler.send_header("last-modified", handler.date_time_string(os.path.getmtime(path)))
        handler.send_header("cache-control", cache_control)
        handler.end_headers()
        handler.wfile.write(code)
    except IndexError:
        handler.send_error(400, "Code type not supported.")
    except FileNotFoundError as e:
        handler.file_not_found(e)

def serve_python(path, Handler, params=None):
    try:
        if path[-3:] == ".py":
            module_name == path[:-3]
        else:
            module_name = path
        module = import_module(f"{module_name}",)
        
        if params is None:
            output = module.main(handler=Handler)
        else:
            output = module.main(handler=Handler, **params)
        
        if output is None:
            #Requests page reset if python page does not output a redirect address
            Handler.send_error(205)
            Handler.end_headers()
            return
        elif output == "!":
            return
        else:
            #Asks browser to redirect client to output
            Handler.send_response(303)
            Handler.send_header("location", output)
            Handler.end_headers()
            return

    except FileNotFoundError as e:
        Handler.file_not_found(e)
    except ModuleNotFoundError as e:
        Handler.file_not_found(e)
    except ImportError as e:
      Handler.file_not_found(f"Error: Unable to import '{module_name}': {e}")


class Handler(UpgradedBaseHTTPRequestHandler):

    def __init__(self, *args, **kwargs):
        self.session_manager = session_manager
        super().__init__(*args, **kwargs)
    
    def file_not_found(self, error):
        self.log_error(f"FileNotFoundError: {error}")
        self.send_error(404)
        self.end_headers()
    
    def fail(self, message="", code=400):
        if isinstance(message, str):
            ctype = "text/html"
        else:
            ctype = "application/json"
            message = json.dumps(message)
        message = message.encode("utf-8")
        self.send_response(code)
        self.send_header("content-type", ctype)
        self.send_header("content-length", len(message))
        self.end_headers()
        self.wfile.write(message)
        return
    
    def send_cookie(self, cookie):
        if not hasattr(self, "_headers_buffer"):
            self._headers_buffer = []
        self._headers_buffer.append(cookie.output().encode()+b"\r\n")
        
        
    def get_session(self):
        # Check if a session ID is present in the cookies
        if "session_id" in self.cookies:
            #Get the session and check whether it is active or expired
            self.session_id = self.cookies["session_id"].value.replace("\"","")
            self.session = session_manager.get_session(self.session_id)
            expired = self.session.check_session_expired()

            if expired:
                #Delete references to expired session and create new session
                del session_manager.sessions[self.session_id], self.session
                self.session_id = session_manager.create_session()
                self.session = session_manager.get_session(self.session_id)
            
            else:
                #Assign session a new session id for security
                self.session_id = session_manager.update_id(self.session_id)
                #self.session is updated automatically
        else:
            # If no session ID is present, create a new session
            self.session_id = session_manager.create_session()
            self.session = session_manager.get_session(self.session_id)
        
        #Set session id cookie
        self.session_id_cookie = cookies.SimpleCookie({
            "session_id": self.session.id})
        self.session_id_cookie["session_id"].update({
            "expires": self.date_time_string(self.session.hard_expires),
            "httponly": True,})
    
    def do_GET(self):
    #Handle GET requests
        print("------------------Handler.do_GET()------------------")
        #Parse cookies from header
        try:
            c_dic = {k.replace(" ",""): v.replace(" ","") for kvpair in self.headers.get("cookie").split(";") for k, v in [kvpair.split("=",1)]}
        except AttributeError:
            c_dic = {}
        self.cookies = cookies.SimpleCookie(c_dic)
        
        #Get a session
        self.get_session()
        self.send_cookie(self.session_id_cookie)
        
        #parse url for path and params
        req = parse.urlparse(self.path)
        self.params = parse.parse_qs(req.query)
        
        print(f"Path: {self.path}")
        print(f"params: {self.params}")
        print(f"Cookies recieved Dict: {c_dic}")
        print(f"Session Info: {self.session}")
        
        #Set path to welcome page if no path or 'index' provided
        path = "/index.html" if req.path == "/" else req.path
        
        #Check file extension
        ext = get_extension(path)
        if ext is None:
            ext = ".html"
            path = path + ".html"
        
        path = f".{path}" #add . to start of path such path starts with ./
        if type(ext) is int:
            #Unexpected url parsing error
            self.send_error(ext) #currently ext = 400 if it is int
            self.end_headers()
        
        elif ext == ".css":
            serve_css(path, self)
        
        elif ext == ".ico":
            def serve_ico(path, Handler):
                Handler.send_error(404)
                Handler.end_headers()
            serve_ico(path, self)
        
        elif ext in [".svg", ".jpg", ".webp", ".png", ".jpeg", ".gif"]:
            serve_image(path, ext, self)
        
        elif ext in [".js", ".wasm"]:
            serve_code(path, ext, self)
        
        else:
            #Deals primarily with .html extensions but will catch others
            #Should process html docs or reroute docs
            
            #Search for route in routes folder
            service, target = reroute(f"./routes/get{path[1:]}", self)
            
            #Not found in routes folder, search verbatim
            if service is None:
                message1 = target
                print("not found in routes/get: attempting searching verbatim")
                service, target = reroute(path, self)
                #Not found send error
                if service is None:
                    message2 = target
                    self.file_not_found(f"Route: {message1}; Absolute: {message2}")
                    return
 
            service(target, self, self.params)
    
    def do_POST(self):
    #Handle GET requests
        print("------------------Handler.do_POST()------------------")
        #Parse cookies from header
        try:
            c_dic = {k.replace(" ",""): v.replace(" ","") for kvpair in self.headers.get("cookie").split(";") for k, v in [kvpair.split("=",1)]}
        except AttributeError:
            c_dic = {}
        self.cookies = cookies.SimpleCookie(c_dic)
        
        #Get a session
        self.get_session()
        self.send_cookie(self.session_id_cookie)
        
        #Parse Request
        req = parse.urlparse(self.path)
        print(self.path)
#        print(req)

        #Get content details
        content_type = self.headers.get("Content-Type")
        content_length = int(self.headers.get("Content-Length"))
        
        #Parse content (to dict)
        if content_type.startswith("application/x-www-form-urlencoded"):
            request_content = parse.parse_qs(self.rfile.read(content_length).decode('utf-8'))
        elif content_type.startswith("multipart/form-data"):
            mp_data = decoder.MultipartDecoder(self.rfile.read(content_length), content_type)
            request_content = {"mp-data": mp_data}
        elif content_type.startswith("application/json"):
            request_content = json.loads(self.rfile.read(content_length).decode('utf-8'))
        else:
            request_content = self.rfile.read(content_length).decode('utf-8')
        
        #Check file extension
        path = req.path
        ext = get_extension(path)
        if ext is None:
            ext = ".html"
            path = path + ".html"
        
        if type(ext) is int:
            #Unexpected url parsing error
            self.send_error(ext) #currently ext = 400 if it is int
            self.end_headers()
        else:
            #Search for route in routes folder
            service, target = reroute(f"./routes/post{path}", self)
            
            #Not found in post_routes folder, search verbatim
            if service is None:
                message1 = target
                print("not found in routes/post: attempting searching verbatim")
                service, target = reroute(path, self)
                #Not found send error
                if service is None:
                    message2 = target
                    self.file_not_found(f"Route: {message1}; Absolute: {message2}")
                    return
 
            service(target, self, request_content)



def run(server_class=HTTPServer, handler_class=Handler):
    default_port_num = 8020
    if len(sys.argv) > 1:
        try:
            port_num = int(sys.argv[1])
        except ValueError as e:
            print(f"Invalid Port Number Error: [{e}]\nContinuing with default port {default_port_num}.")
            port_num = default_port_num
    else:
        port_num = default_port_num
    server_address = ('127.0.0.1', port_num)
    httpd = server_class(server_address, handler_class)
    try:
        print(f"Starting server on port {server_address}")
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nKeyboard Interrupt recieved. Exiting...\n\
        \b\b\b\b=======================================================")
        sys.exit()


if __name__=="__main__":
    session_manager = SessionManager(soft_timeout=1200, hard_timeout=7200)
    run()

