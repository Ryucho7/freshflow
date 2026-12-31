"""구역별 LOT 수량과 기한을 관리한다. 시간은 영업 시작 이후 가상 경과 시간이다."""


def discount(left):
    """판매 중단은 할인보다 먼저 적용한다."""
    if left<=0:
        raise ValueError("기한 경과")
    return 30 if left<=2 else 15 if left<=6 else 0


def eligible(lots,now):
    return [r for r in lots if r["expires"]>now and not r["hold"]]


class Lots:
    def __init__(self):
        self.rows={}
        self.hour=0
        self.series=[]

    def add(self,code,sku,on,rack,life):
        """같은 입고 코드는 재처리하지 않는다."""
        if code in self.rows or min(on,rack)<0 or life<=0:
            raise ValueError("입고 코드")
        self.rows[code]=dict(code=code,sku=sku,on=on,rack=rack,expires=self.hour+life,hold=False,
                             waste=0,inbound=on+rack,sold=0)

    def advance(self,hours):
        """기한에 도달한 재고는 한 번만 폐기하고 다시 판매 가능 수량으로 세지 않는다."""
        if type(hours)!=int or hours<=0:
            raise ValueError("시간")
        self.hour+=hours
        lost=0
        for row in self.rows.values():
            if row["expires"]<=self.hour:
                n=row["on"]+row["rack"]
                row["on"]=row["rack"]=0
                row["waste"]+=n
                lost+=n
        self.series.append([self.hour,lost])
        return lost

    def restore(self,code):
        """반품은 원 LOT로 추적하며 경과품은 폐기, 회수품은 격리를 유지한다."""
        r=self.rows[code]
        if r["sold"]<=0:
            raise ValueError("추가 반품 불가")
        r["sold"]-=1
        if r["expires"]<=self.hour:
            r["waste"]+=1
            return "폐기"
        r["on"]+=1
        return "격리" if r["hold"] else "복원"

    def audit(self):
        """모든 입고 단위가 판매, 폐기, 매대 또는 창고 중 한 곳에만 있어야 한다."""
        for r in self.rows.values():
            counts=[r[k] for k in ("on","rack","sold","waste")]
            if min(counts)<0 or sum(counts)!=r["inbound"]:
                raise ValueError("수불 불일치")
        return sum(r["waste"] for r in self.rows.values())
