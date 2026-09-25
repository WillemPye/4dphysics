import os
import base64
import time
import email

class SessionManager:

    class Session(dict):
    
        dt = lambda ts: email.utils.formatdate(ts, usegmt=True)
    
        def __init__(self, id, soft_timeout, hard_timeout, **kwargs):
            super().__init__(**kwargs)
            self.id = id
            self.soft_timeout = soft_timeout
            self.hard_expires = time.time() + hard_timeout
            self.update_expires()
            self["login"] = False
        
        def __str__(self):
            attr_dic = {
                "id": self.id,
                "expires": SessionManager.Session.dt(self.expires),
                "hard_expires": SessionManager.Session.dt(self.hard_expires),
                }
            attr_dic.update(self)
            return attr_dic.__str__()

## Method is likley to be unused
#        def replace_data(self, new_data):
#            self.clear()
#            self.update(new_data)
            
        def update_expires(self):
            self.expires = min([time.time() + self.soft_timeout, self.hard_expires])
        
        def check_session_expired(self):
            if time.time() < self.expires:
                return False #Session has not expired
            return True #Session expired
    
    def empty_session(cls, id, soft_timeout, hard_timeout):
    #Defines what an empty session is
        return cls.Session(id, soft_timeout, hard_timeout)
        
    def __init__(self, soft_timeout=1200, hard_timeout=7200):
    #Create empty sessions dictionary
        self.sessions = {}
        self.soft_timeout = soft_timeout
        self.hard_timeout = hard_timeout
    
    def touch_session(self, session_id):
    #checks if there is a session at session id, if not creates a session there. No return.
        if session_id not in self.sessions:
            self.sessions[session_id] = self.empty_session(session_id, self.soft_timeout, self.hard_timeout)

    def create_session(self):
    #Create a new random session id and assign an empty session to it and return the session id
        session_id = base64.b64encode(os.urandom(16)).decode('utf-8')
        self.sessions[session_id] = self.empty_session(session_id, self.soft_timeout, self.hard_timeout)
        return session_id
    
    def update_id(self, old_id):
    #Create a new random session id for an exsisting session and and remove the reference to the old session id.
        self.touch_session(old_id)
#        session_id = base64.b64encode(os.urandom(16)).decode('utf-8')
        session = self.sessions[old_id]
#        session.id = session_id #Update sessions id attribute
        session.update_expires() #Reset session expiry
#        self.sessions[session_id] = session #Create new reference to session using new session id
#        del self.sessions[old_id]
#        return session_id
        return old_id

    def get_session(self, session_id):
    #Finds session at session id and returns it, if session id does not have a session creates one and returns it
        self.touch_session(session_id)
        session = self.sessions.get(session_id)
        return session
