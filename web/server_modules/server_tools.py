#Contains functions for use in server.py
# --> get_extension(path): str --> str /(NoneType/int)
#         Takes in a path and returns the extension, or None for no extension
#         or 400 for incorrect path format.
#
# --> extract_quote(string, **kwargs): str --> str
#         kwargs = {punct_mark: str, open_mark: str, close_mark: str,}
#         Takes in a string and returns the contents inside the specified
#         markers or None if the markers are not found.
#
# --> get_tag(tag_type, doc, max_iter=None): str, str, int --> str /(NoneType)
#         Takes in tag type to search for and doc to search both as strings
#         and max iter as an int or None, if max_iter is none it will search
#         the entire document else it will search the first {max_iter} tags.
#         Returns the contents of the first tag containing tag_type or None
#         if specified tag not present
#
# --> get_doctype(path, max_iter=None): str, int --> str /(str/FileNotFoundError)
#         Takes in a path to a file and returns the doctype form the !DOCTPYE
#         tag of the file. Returns FileNotFoundError or string error message
#         for failure.
#
# --> parse_reroute_doc(reroute_doc_path, max_iter = None): str, int --> str /(str/FileNotFoundError)
#         Takes in path to a reroute file and returns the service and target
#         of the reroute. Returns FileNotFoundError or string error message
#         for failure.

def get_extension(path):
#path should be a parse.urlparse.path string format

    if path [0] != "/":
    #unexpected url parsing issue
        return 400
    
    try:
    #try to find extension starting with "."
        idx = path.index(".")
        extension = path[idx:]
        return extension
    
    except ValueError:
    #No extension Found
        return None


def extract_quote(string, **kwargs):
#Takes in string and returns 1st quote in string
#Use kwargs punct_mark or open_mark and close mark to specify how quotes are demarcated
    #Get kwargs
    punct_mark = kwargs.get("punct_mark")
    open_mark = kwargs.get("open_mark")
    close_mark = kwargs.get("close_mark")
    open_close = bool(open_mark) and bool(close_mark)
    
    #Open and Close are different case
    if open_close and open_mark != close_mark:
        try:
            string = string.split(open_mark,1)[1]
            string = string.split(close_mark,1)[0]
            return string
        except IndexError: #No quote found
            return None
    
    #Set punct_mark
    if open_close and open_mark == close_mark and not punct_mark:
        punct_mark = open_mark
    if not punct_mark:
        punct_mark = "'"
    
    #punct_mark case
    try:
        string = string.split(punct_mark, 2)
        assert len(string) == 3, f"String should split into 3 parts not {len(string)}"
        return string[1] #Return middle element
    except AssertionError as e: #No quote found
        #print(f"AssertionError: {e}")
        return None

def get_tag(tag_type, doc, max_iter=None):
    if max_iter is None:
        max_iter = len(doc)
    
    idx = 0
    for i in range(max_iter):
        try:
            if idx >= len(doc):
                #All tags checked unsuccessfully, return None
                return None
            
            tag = extract_quote(doc[idx:], open_mark="<", close_mark=">")
            
            if tag is None:
                #Failed to find a tag in remaining part of doc, return None
                return None
            
            tag.index(tag_type) #Raises ValueError if tag_type not found
            
            #tag_type found, return tag
            return tag
        
        except ValueError:
            #tag does not contain tag_type, move index forward
            tag_end_idx = doc[idx:].index(">")
            idx += tag_end_idx +1
            continue
        
        except Exception as e:
            #Unexpected Error
            print(f"Unexpected Error: {e}")
            return None
        
    
    #Exceeded max_iter, return None
    return None

def get_doctype(path, max_iter=None):
    try:
        with open(path, "r") as f:
            doc = f.read()
    except FileNotFoundError as e:
        return e
    
    doctype_tag = get_tag("!DOCTYPE", doc, max_iter)
    if doctype_tag is None:
        return "no_tag"
    try:
        doctype_tag = doctype_tag.split()
        doctype = doctype_tag[1]
        return doctype
    
    except IndexError:
        #No space found in doctype_tag, unable to identify doctype
        return "bad_tag"

def parse_reroute_doc(reroute_doc_path, max_iter = None):
    try:
        with open(reroute_doc_path, "r") as f:
            reroute_doc = f.read()
    except FileNotFoundError as e:
        return e, None
    
    service_tag = get_tag("service", reroute_doc, max_iter)
    target_tag = get_tag("target", reroute_doc, max_iter)
    
    if service_tag is None or target_tag is None:
        return "missing_tag", None
    
    try:
        service_tag = service_tag.split()
        service = service_tag[1]
        target_tag = target_tag.split()
        target = target_tag[1]
        return service, target
    
    except IndexError:
        #Unable to parse service tag or target tag
        return "bad_tag"
    
