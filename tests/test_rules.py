"""외부 서버 없이 이 프로젝트의 규칙과 장애 경계를 확인한다."""
import sys,pathlib,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"src"))
from fresh import *


class Rules(unittest.TestCase):
    def test_clock(self):
        """기한 경계에 있는 상품은 할인보다 먼저 판매를 막는다."""
        self.assertEqual([discount(n) for n in (7,6,3,2,1)],[0,15,15,30,30])
        with self.assertRaises(ValueError):
            discount(0)

    def test_expiry(self):
        """시간을 다시 진행해도 폐기를 중복하지 않는다."""
        s=Lots()
        s.add("A",2,5,1,2)
        s.add("B",2,0,8,8)
        with self.assertRaises(ValueError):
            s.add("A",2,5,1,2)
        self.assertEqual(s.advance(2),6)
        self.assertEqual(s.advance(1),0)
        self.assertEqual(s.audit(),6)
        self.assertEqual([x["code"] for x in eligible(s.rows.values(),3)],["B"])

    def test_return(self):
        """회수 대상은 격리하고 기한이 지나면 폐기로 이동한다."""
        s=Lots()
        s.add("A",2,2,0,2)
        s.rows["A"].update(hold=True,sold=2,on=0)
        self.assertEqual(s.restore("A"),"격리")
        self.assertFalse(eligible(s.rows.values(),0))
        s.advance(2)
        self.assertEqual(s.restore("A"),"폐기")
        self.assertEqual(s.audit(),2)
        with self.assertRaises(ValueError):
            s.restore("A")
        s.rows["A"]["rack"]=1
        with self.assertRaises(ValueError):
            s.audit()
