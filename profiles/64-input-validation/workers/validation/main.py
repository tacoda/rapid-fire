"""Input Validation — schema validation and sanitization.

Validate all inputs at the boundary. Reject invalid data
early with clear error messages. Sanitize to prevent injection.

Functions:
  val::validate  — validate input against schema
  val::sanitize  — sanitize string inputs
  val::process   — validate then process
"""
import os, sys, threading, json, re, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="val"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="val:data"
SCHEMAS={
    "user":{"name":{"type":"string","min":1,"max":100,"pattern":r"^[a-zA-Z0-9 _-]+$"},"email":{"type":"string","pattern":r"^[^@]+@[^@]+\.[^@]+$"},"age":{"type":"integer","min":0,"max":150}},
    "product":{"name":{"type":"string","min":1,"max":200},"price":{"type":"number","min":0},"sku":{"type":"string","pattern":r"^[A-Z0-9-]+$"}},
}
def validate(payload):
    body=payload.get("body",{})
    schema_name=body.get("schema","user")
    data=body.get("data",{})
    schema=SCHEMAS.get(schema_name)
    if not schema:
        return {"status_code":400,"body":{"error":"unknown schema","available":list(SCHEMAS.keys())}}
    errors=[]
    for field,rules in schema.items():
        val=data.get(field)
        if val is None:
            errors.append({"field":field,"error":"required"})
            continue
        if rules.get("type")=="string":
            if not isinstance(val,str):
                errors.append({"field":field,"error":"must be string"})
            elif len(val)<rules.get("min",0):
                errors.append({"field":field,"error":f"min length {rules['min']}"})
            elif len(val)>rules.get("max",9999):
                errors.append({"field":field,"error":f"max length {rules['max']}"})
            elif rules.get("pattern") and not re.match(rules["pattern"],val):
                errors.append({"field":field,"error":"format invalid"})
        elif rules.get("type")=="integer":
            if not isinstance(val,int):
                errors.append({"field":field,"error":"must be integer"})
            elif val<rules.get("min",-9999) or val>rules.get("max",9999):
                errors.append({"field":field,"error":f"range {rules.get('min')}-{rules.get('max')}"})
        elif rules.get("type")=="number":
            if not isinstance(val,(int,float)):
                errors.append({"field":field,"error":"must be number"})
            elif val<rules.get("min",-999999):
                errors.append({"field":field,"error":f"min {rules['min']}"})
    if errors:
        return {"status_code":422,"body":{"valid":False,"errors":errors}}
    return {"status_code":200,"body":{"valid":True,"data":data}}
def sanitize(payload):
    body=payload.get("body",{})
    text=body.get("text","")
    # Remove potential XSS
    cleaned=re.sub(r"<script[^>]*>.*?</script>","",text,flags=re.DOTALL|re.IGNORECASE)
    cleaned=re.sub(r"<[^>]+>","",cleaned)
    cleaned=re.sub(r"javascript:","",cleaned,flags=re.IGNORECASE)
    cleaned=re.sub(r"on\w+\s*=","",cleaned,flags=re.IGNORECASE)
    # Remove SQL injection patterns
    cleaned=re.sub(r"('|(\-\-)|(;)|(\|\|)|(\*))","",cleaned)
    return {"status_code":200,"body":{"original":text,"sanitized":cleaned,"changed":text!=cleaned}}
def process(payload):
    body=payload.get("body",{})
    schema_name=body.get("schema","user")
    data=body.get("data",{})
    # First validate
    v_result=validate({"body":{"schema":schema_name,"data":data}})
    if v_result["status_code"]!=200:
        return v_result
    # Then sanitize string fields
    cleaned={}
    for k,v in data.items():
        if isinstance(v,str):
            s_result=sanitize({"body":{"text":v}})
            cleaned[k]=s_result["body"]["sanitized"]
        else:
            cleaned[k]=v
    item_id=str(uuid.uuid4())[:8]
    _s("state::set",{"scope":SCOPE,"key":item_id,"value":{"id":item_id,**cleaned,"created_at":datetime.now(timezone.utc).isoformat()}})
    return {"status_code":201,"body":{"id":item_id,"data":cleaned}}
worker.register_function("val::validate",validate)
worker.register_function("val::sanitize",sanitize)
worker.register_function("val::process",process)
for m,p,f in [("POST","/val/validate","val::validate"),("POST","/val/sanitize","val::sanitize"),("POST","/val/process","val::process")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("val worker: input validation and sanitization"); threading.Event().wait()
