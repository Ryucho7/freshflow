"""외부 계정이나 인프라 없이 실행하는 FreshFlow 합성 예제다."""
import pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).parent/"src"))
from fresh import *

s=Lots()
s.add("A",2,6,0,2)
print(discount(2),s.advance(2),s.audit())
