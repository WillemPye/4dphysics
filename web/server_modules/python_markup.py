from .server_tools import extract_quote

class Markup():
    
    @staticmethod
    def get_file_text(path):
    #Returns file text or empty string from a path input
        try:
            with open(path, "r") as f:
                text = f.read()
            return text
        except FileNotFoundError as e:
            print(f"FileNotFoundError: {e}")
            return ""
        
    class Token():
    #Base class for all parsing tokens
        def __init__(self, text):
            self.text = text
        def __repr__(self):
            t = type(self)
            _, _, t = str(t).split(".")
            t = t[:-2]
            string = f"Instance of {t}\n\tSpecifcally {type(self)}"
            return string
        def __str__(self):
            rep = self.__repr__().split("\n")
            return rep[0]
        def set_output(self):
            self.output = self
    
    class SpecialToken(Token):
    #Base class for parsing special tokens
        def __init__(self, text, inner):
            super().__init__(text)
            self.inner = inner
            self.value = self.inner.split(" ", 1)[1]
        def __repr__(self):
            rep = super().__repr__()
            rep = rep.split("\n\t")
            rep.insert(2, f"self.inner: '{self.inner}'")
            rep = "\n\t".join(rep)
            return rep
        def __str__(self):
            return f"{super().__str__()} with value \"{self.value}\""

    class IncludeToken(SpecialToken):
    #Class for INCLUDE statement tokens
        def __init__(self, text, inner):
            super().__init__(text, inner)
        def set_output(self):
            output = Markup.get_file_text(self.value)
            self.output = Markup.Token(output)
            
    class PythonToken(SpecialToken):
    #Class for PYTHON statement tokens
        def __init__(self, text, inner, handler):
            super().__init__(text, inner)
            self.handler = handler
        def set_output(self):
            #Execute code
            self.executable = Markup.Executable(self.value)
            self.executable.execute(self.handler)
            #Convert outputs to strings
            output = []
            for item in self.executable.output:
                try:
                    output.append(str(item))
                except:
                    continue
            #Assemble final output
            self.output = "".join(output)
            self.output = Markup.Token(self.output)
    
    class RemoveToken(SpecialToken):
    #Class for REMOVE statement tokens
    #Currently has no action
        def __init__(self, text, inner):
            super().__init__(text, inner)
        def set_output(self):
            output = ""
            self.output = Markup.Token(output)
            

    class Executable():
        def __init__(self, code):
            self.code = str(code)
    
        def execute(self, handler,  **kwargs):
        #Anything the code needs access to should be part of handler
        #Alternatively use key-word args
        #Add outputs to output list
            output = []
            input = kwargs
            try:
                exec(self.code)
            except Exception as e:
                print(e)
            self.output = output
        
    
    def __init__(self, path, handler=None):
    #Get the text to markup and handler instance for dynamic content
        self.handler = handler
        self.path = path
        self.text = self.__class__.get_file_text(self.path)
    
    def get_some_break_points(self, break_string, break_after_string):
    #break_string is the substring to search for.
    #break after string is a bool, True means breakpoint placed after substring, Flase breakpoint placed before substring.
        str_length = len(break_string)
        idx = 0
        bonus = str_length if break_after_string else 0
        while True:
            #Set text to search in
            remaining_text = self.text[idx:]
            #Get position of substring in remaining text
            pos = remaining_text.find(break_string)
            if pos == -1:
                break #substring not found in remaining text, all instances have now been found
            else:
                idx += pos #Get absolute position from relative position
                self.break_points.append(idx + bonus) #Add to list
                idx += str_length #Increment index to stop rpeatedly finding same substring instance.
                
    def get_and_sort_all_break_points(self):
        #Get and sort breakpoints
        self.break_points = []
        self.get_some_break_points("<<",False)
        self.get_some_break_points(">>", True)
        self.break_points.sort()
        
        if len(self.break_points) == 0:
        #Handle no breakpoints case
            self.break_points = [0, None]
            return
        
        #List must start with 0 and end with None to ensure first and last tokens are correct
        if self.break_points[0] != 0:
            self.break_points.insert(0, 0)
        if self.break_points[-1] >= len(self.text):
            #Remove last item if it is outside of valid index range
            self.breakpoints.pop(-1)
        self.break_points.append(None)
    
    def tokenize_substrings(self):
        for sub in self.sub_strings:
            if sub == "":
                continue #Ignore empty strings
            #Search for special tags
            q = extract_quote(sub, open_mark="<<", close_mark=">>")
            #Create token and add to list
            if q is None:
                self.tokens.append(self.Token(sub))
            elif q.startswith("INCLUDE"):
                self.tokens.append(self.IncludeToken(sub, q))
            elif q.startswith("PYTHON"):
                self.tokens.append(self.PythonToken(sub, q, self.handler))
            elif q.startswith("REMOVE"):
                self.tokens.append(self.RemoveToken(sub, q))
            else:
                self.tokens.append(self.Token(sub))
    
    def parse_to_tokens(self):
        #Reset tokens list and find breakpoints
        self.tokens = []
        self.get_and_sort_all_break_points()
        
        #Get list of substrings from breakpoints
        self.sub_strings = [self.text[start:end] for start, end in zip(self.break_points[:-1], self.break_points[1:])]
        
        #Sequentially convert each substring to the appropriate token
        self.tokenize_substrings()
        
    def process_tokens(self):
        #Run each tokens set_output method to generate outputs
        [tok.set_output() for tok in self.tokens]
        
        #Overwrite self.tokens list with each tokens output token
        self.tokens = [tok.output for tok in self.tokens]
        
        #Reassemble text from output tokens text attribute
        self.text = "".join([""]+[tok.text for tok in self.tokens]+[""])

    def incrementSTC(self):
        #Increments the special token count in the list comprehension in run
        self.special_tokens_cnt += 1
    
    def run(self):
        while True:
            #Generate list of tokens from text
            self.parse_to_tokens()
            
            #Check for Special Tokens
            self.special_tokens_cnt = 0
            [self.incrementSTC() for tok in self.tokens if isinstance(tok, self.SpecialToken)]
            if self.special_tokens_cnt == 0:
                #No special tokens left to process
                break
            #Process Special Tokens and reassemble text
            self.process_tokens()

        self.text = self.text.replace("<!DOCTYPE html-dynamic>","<!DOCTYPE html>")
        return self.text

        
if __name__ == "__main__":
##Testing code
    example_path = "dynamic_html_pages/contact.html"
    handler = None
    markup = Markup(example_path, handler=handler)
    output = markup.run()
    print(output)
    with open("temp/output.html", "w") as f:
        f.write(output)

