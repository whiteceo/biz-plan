# 통일 모델 v3 (2026-11-06, 레드팀). 기준 가정표 research/baseline-assumptions.md 6장의 값을 그대로 코드로 둔다.
# 세 팀(상품·BM·기술운영)은 결론 숫자를 이 파일로 낸다. 실행: python3 research/unified/model_v3.py
# 판정 기준: 사내 인력 포함 지속 월 흑자(그달부터 15년 끝까지 매달 영업이익 ≥ 0), 착수 후(개발 기간 포함). 실질 기준(물가 상승은 가격·비용 모두 같은 비율 → 생략).
import sys, os
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', 'product')); sys.path.insert(0, os.path.join(H, '..', 'tech-ops'))
from target import DEV, OPT, EXT, CAPEX_BASE, DEV_MONTHS, stage_of, ym
import round4 as R
import costcalc as T

# ---- 통일 입력값 [가정, 근거는 기준 가정표 6장] ----
MGMT = 660            # 관리 묶음: 사업 책임자 0.3명 360 + G&A 0.25명 200(수납·대사·세무·법무·인사 포함) + 보험·사무 100[자리표시자]
TECH_GA = 80 + 30 + 25  # 기술운영 fixed()의 수납 80·세무 30·법무 25 → MGMT의 G&A와 겹쳐 뺀다
SALES = 150           # 1곳당 별도 영업(제21조 분리), 범위 75~200
ONB = 100             # 1곳당 도입(방문 1회 + 원격 4주) = 65 + 35, 범위 65~125
CH1, CH = .035, .02   # 첫해 해지, 이후 해지
BAD = .01             # 대손 매출의 1% [자리표시자]. 결제 수수료 0(세금계산서·계좌이체)
N_BASE = 3            # 매달 신규
SEC = 42              # 외부 취약점 점검 연 500만(현행 구상에도 필요)

def sim(plan, N, a, v, ch=CH, ch1=CH1, onb=ONB, sales=SALES, months=180):
    dm = DEV_MONTHS + plan['add_dev']
    cum = -(CAPEX_BASE + plan['add_once'] + (plan['add_fixed'] + EXT) * plan['add_dev']); low = cum
    co = []; last = 0; op = 0
    for m in range(1, months + 1):
        co = [(g + 1, c * (1 - (ch1 if g < 12 else ch))) for g, c in co] + [(0, N)]
        n = sum(c for _, c in co); _, F = stage_of(n); F += plan['add_fixed']
        op = n * (a - v) - F - N * (onb + sales); cum += op; low = min(low, cum)
        if op < 0: last = m
    be = last + 1 + dm if last < months else None
    return dict(be=be, low=round(-low / 1e4, 1), n=round(n), op=round(op))

# ---- 안 정의 ----
def plan_E(case='기본'):
    ops = {'기본': 1.0, '낮음': .5, '높음': 1.5}[case]
    return dict(add_fixed=ops * DEV + SEC + MGMT, add_dev=0, add_once=0)
def plan_G(case='기본', step=True):
    k = {'기본': 1, '낮음': 2, '높음': 3}[case]
    return dict(add_fixed=T.fixed(case, step) - TECH_GA * (1 if case == '기본' else 1) + MGMT,
                add_dev=T.add_months(k, step), add_once=T.once(case, step))
def econ_G(price, case='기본', step=True, stress=False):
    mix = (.55, .45, 0) if step else R.MIX['기본']
    kw = dict(ai=R.AI_S, v1=23) if stress else {}
    a, v, g3, _ = T.econ(T.PRICE[price], case, mix, **kw)   # 변동비에 대손 1% 포함(BILL=0)
    return a, v, g3

SCN = {'기본': (N_BASE, CH, False), '스트레스': (N_BASE, .03, True), '보수': (2, .03, True)}
def results(case='기본'):
    out = []
    a, v = 80, 29 + 80 * BAD
    out.append(('현행 구상(E) + 운영 인력', '80만', {s: sim(plan_E(case), N, a, v, ch=c) for s, (N, c, _) in SCN.items()}))
    for step, nm in ((True, '단계 출시 그레이드 구조(T2: 공용 기본·공용 상위 먼저)'), (False, '세 그레이드 동시 출시(T3)')):
        for price in ('하단 가정가', '가치가'):
            res = {}
            for s, (N, c, st) in SCN.items():
                a, v, g3 = econ_G(price, case, step, st)
                res[s] = sim(plan_G(case, step), N, a, v, ch=c, onb=ONB + g3)
            out.append((nm, f"{price}({econ_G(price, case, step)[0]}만)", res))
    return out

def need_price(step=True, target=60):
    # 기본 시나리오에서 지속 월 흑자 ≤ target개월(착수 후)이 되는 하단 가정가 배수
    for k in range(100, 300):
        tab = {g: (x * k / 100, y * k / 100) for g, (x, y) in T.PRICE['하단 가정가'].items()}
        a, v, g3, _ = T.econ(tab, '기본', (.55, .45, 0) if step else R.MIX['기본'])
        r = sim(plan_G('기본', step), N_BASE, a, v, onb=ONB + g3)
        if r['be'] and r['be'] <= target: return k / 100, a, round(tab['G1'][1])

if __name__ == '__main__':
    for case in ('기본', '낮음', '높음'):
        print(f'\n## 산정 {case} | 안 | 가격 | 기본(흑자/최대 적자/15년 뒤 고객·월 영업이익) | 스트레스 | 보수')
        for nm, pr, res in results(case):
            f = lambda r: f"{ym(r['be']) if r['be'] else '15년 안에 없음'}/{r['low']}억"
            b = res['기본']
            print(f"{nm} | {pr} | {f(b)}/{b['n']}곳·{b['op']:,} | {f(res['스트레스'])} | {f(res['보수'])}")
    for t in (60, 84):
        k = need_price(True, t); print(f'\n단계 출시(T2)가 기본에서 착수 후 {t // 12}년 안에 흑자가 되는 가격: 하단 가정가 × {k[0]} = 1곳 월 {k[1]}만 원(공용 기본 50~99인 {k[2]}만 원)')
    print('민감도(T2 가치가 기본):', ' · '.join(f"{lab} {ym(sim(plan_G(), N_BASE, *econ_G('가치가')[:2], **kw)['be'])}" for lab, kw in
          (('기준', {}), ('영업 75', dict(sales=75)), ('영업 200', dict(sales=200)), ('도입 65', dict(onb=65)), ('첫해 해지 2%', dict(ch1=.02)), ('첫해 해지 5%', dict(ch1=.05)))))
