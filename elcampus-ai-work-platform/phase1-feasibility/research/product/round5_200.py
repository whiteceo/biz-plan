# 라운드 5: 월 200만 원 상품(업무 AI 관리형 정액안, P200) 재무 계산. 단위 만 원/월, 부가세 별도.
# white님 결정(2026-12-16 "월 200만원 상품으로 진행"). 기준: research/baseline-assumptions.md 6장(v3)과 unified/model_v3.py.
# 기준 가정과 다른 값은 표시한다: 도입 비용(확장 도입), 별도 영업비(200), 사람 지원 인력(계단 고정비).
# 실행: python3 research/product/round5_200.py
import sys, os, math
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', 'unified'))
import model_v3 as M
from target import CAPEX_BASE, DEV_MONTHS, EXT, stage_of, ym

# ---- 입력 [가정, 근거는 product-offer.md 13장] ----
PRICE = 200                 # white님 결정
V_PLAT = 17 + 6 + 2         # 공용 변동비 17(BM 13.4) + 업무 맥락 AI 상한 2배(원가 3→6, 11.2·stress 값) + 안전 기록 지원 2
TRAVEL = 8                  # 월 1회 방문 교통·출장 [가정: 수도권 밖 제조 현장 포함 평균]
MGR_COST = 550              # AI 전환 매니저 1명 월 인건비(4대 보험·복리 포함) [가정, 비교: 상용근로자 월 임금 418.8만 2025 상반기 × 1.3]
MGR_CAP = 10                # 매니저 1명당 고객 수 [가정, 비교: Gainsight 2022 고접촉 22곳·중접촉 49곳]
LEAD_AT = 5                 # 매니저 5명부터 팀장 1명(+200 차액) [가정]
ONB = 160                   # 확장 도입: 방문 2회 + 원격 8주(기준 100 + 8주 정착 60, 레드팀 완전성 점검 값)
SALES = 200                 # 별도 영업: 기준 150보다 높임(대표 결정·방문 2회) [가정, 범위 150~300]
CH1, CH = M.CH1, M.CH

def sim(N=3, price=PRICE, vplat=V_PLAT, mgr=MGR_COST, cap=MGR_CAP, onb=ONB, sales=SALES, ch=CH, ch1=CH1,
        months=180, plan=None, travel=TRAVEL, min_mgr=1, safe_per=None):
    plan = plan or M.plan_G('기본', True)
    dm = DEV_MONTHS + plan['add_dev']
    cum = -(CAPEX_BASE + plan['add_once'] + (plan['add_fixed'] + EXT) * plan['add_dev']); low = cum
    co = []; last = 0; op = 0; n = 0
    for m in range(1, months + 1):
        co = [(g + 1, c * (1 - (ch1 if g < 12 else ch))) for g, c in co] + [(0, N)]
        n = sum(c for _, c in co); _, F = stage_of(n); F += plan['add_fixed']
        k = max(min_mgr, math.ceil(n / cap - 1e-9)); F += k * mgr + (200 if k >= LEAD_AT else 0)
        if safe_per: F += 300 * (max(1, math.ceil(n / safe_per - 1e-9)) - 1)   # 안전 전문가 증원(첫 1명은 T2 고정비 안)
        v = vplat + travel + price * M.BAD
        op = n * (price - v) - F - N * (onb + sales); cum += op; low = min(low, cum)
        if op < 0: last = m
    be = last + 1 + dm if last < months else None
    return dict(be=be, low=round(-low / 1e4, 1), n=round(n), op=round(op), mgr=k)

f = lambda r: f"{ym(r['be']) if r['be'] else '15년 안에 없음'} / {r['low']}억 / {r['n']}곳·{r['op']:,}"
SCN = {'기본': dict(N=3), '스트레스': dict(N=3, ch=.03, vplat=23 + 12 + 2), '보수': dict(N=2, ch=.03, vplat=23 + 12 + 2)}

def need_price(target, **kw):
    for p in range(80, 400):
        r = sim(price=p, **kw)
        if r['be'] and r['be'] <= target: return p

if __name__ == '__main__':
    print('## [이력: 초안 7, 매니저 10곳·안전 증원 없음] 업무 AI 관리형 정액안(P200), 월 200만 원 | 시나리오 | 지속 월 흑자(착수 후) / 최대 누적 적자 / 15년 뒤 고객·월 영업이익')
    for s, kw in SCN.items(): print(s, '|', f(sim(**kw)))
    print('\n## 산정 폭(T2 플랫폼 비용 낮음·높음, 기본 시나리오)')
    for c in ('낮음', '높음'): print(c, '|', f(sim(plan=M.plan_G(c, True))))
    print('\n## 매달 신규 곳수(기본, 다른 값 동일)')
    for N in (1, 1.5, 2, 2.5, 3, 4): print(f'{N}곳 |', f(sim(N=N)))
    print('\n## 민감도(기본)')
    rows = [('매니저 1명당 6곳', dict(cap=6)), ('매니저 1명당 15곳', dict(cap=15)), ('매니저 1명당 20곳', dict(cap=20)),
            ('매니저 인건비 450', dict(mgr=450)), ('매니저 인건비 668', dict(mgr=668)),
            ('영업 150(기준값)', dict(sales=150)), ('영업 300', dict(sales=300)), ('도입 100(기준값)', dict(onb=100)),
            ('첫해 해지 2%', dict(ch1=.02)), ('첫해 해지 5%', dict(ch1=.05)), ('이후 해지 1%', dict(ch=.01)), ('이후 해지 3%', dict(ch=.03)),
            ('가격 150', dict(price=150)), ('가격 170', dict(price=170)), ('가격 250', dict(price=250))]
    for lab, kw in rows: print(lab, '|', f(sim(**kw)))
    print('\n## 가격 문턱(기본, 매달 3곳 / 2곳 / 1곳): 7년 안·5년 안 흑자에 필요한 월 가격')
    for N in (3, 2, 1):
        print(f'{N}곳: 7년 {need_price(84, N=N)}만 · 5년 {need_price(60, N=N)}만')
    print('\n## 비교: 같은 비용 구조에서 사람 지원 없이(매니저 0, 도입·영업 v3 기준) 가격만 200만 = 상한 참고')
    print(f(sim(mgr=0, min_mgr=0, onb=M.ONB, sales=M.SALES, travel=0)))
    print('\n## 공헌이익(고객 1곳 월, 매니저 10곳 기준): 매출 200 − 플랫폼', V_PLAT, '− 출장', TRAVEL, '− 대손', PRICE * M.BAD,
          '− 매니저', MGR_COST / MGR_CAP, '=', PRICE - V_PLAT - TRAVEL - PRICE * M.BAD - MGR_COST / MGR_CAP)
    print('회수에 필요한 고객 수(고정비 Stage1 + T2 추가 + 관리):', round((3473.5 + M.plan_G()['add_fixed']) / (PRICE - V_PLAT - TRAVEL - PRICE * M.BAD - MGR_COST / MGR_CAP) ,1), '곳 + 매달 신규 비용')

# ---- 비교: 플랫폼을 만들기 전에 같은 200만 원 '사람 서비스'만 파는 경우(검증 경로) ----
# 고객 명의 AI 좌석·고객이 쓰는 협업 도구 그대로(사내 uixlab은 다회사 구조·보안이 없어 외부 고객에 못 씀) + 매니저. 플랫폼 개발·T2 고정비 없음.
# 고정: 관리 묶음 660 + 사업 PM 0.5명 305 + 도구·자료 100 [가정]. 변동: 매니저·출장·대손 + 템플릿·커넥터 도구 10 [자리표시자].
def service_only(N=3, price=PRICE, cap=MGR_CAP, ch=CH, ch1=CH1, months=60):
    # 한계(레드팀 11차): 고정비가 규모에 따라 늘지 않게 잡혀 있다. 15년으로 돌리면 낙관 쪽이다.
    cum = 0; low = 0; co = []; last = 0
    for m in range(1, months + 1):
        co = [(g + 1, c * (1 - (ch1 if g < 12 else ch))) for g, c in co] + [(0, N)]
        n = sum(c for _, c in co); k = max(1, math.ceil(n / cap - 1e-9))
        op = n * (price - TRAVEL - 10 - price * M.BAD) - (660 + 305 + 100 + k * MGR_COST + (200 if k >= LEAD_AT else 0)) - N * (ONB + SALES)
        cum += op; low = min(low, cum)
        if op < 0: last = m
    return dict(be=last + 1 if last < months else None, low=round(-low / 1e4, 1), n=round(n), op=round(op))
if __name__ == '__main__':
    print('\n## 검증 경로: 200만 원 사람 서비스만(플랫폼 개발 없음), 5년')
    for N in (1, 2, 3):
        r = service_only(N); print(f"{N}곳/월 | 지속 월 흑자 {ym(r['be']) if r['be'] else '5년 안에 없음'} / 최대 적자 {r['low']}억 / 5년 뒤 {r['n']}곳·{r['op']:,}")
    for p in (100, 150): r = service_only(3, price=p); print(f"가격 {p}, 3곳 | {ym(r['be']) if r['be'] else '없음'} / {r['low']}억")

# ---- 레드팀 11차 반영(2026-12-16): 현실 묶음 ----
REAL = dict(cap=7, N=2.5, safe_per=40)
if __name__ == '__main__':
    print('\n## 레드팀 11차 반영')
    for lab, kw in (('매니저 7곳(새 기본)', dict(cap=7)), ('매니저 7곳 + 안전 전문가 40곳마다 증원', dict(cap=7, safe_per=40)),
                    ('매니저 10곳 + 안전 증원', dict(safe_per=40)), ('매니저 7곳 + 매달 2.5곳', dict(cap=7, N=2.5)),
                    ('현실 묶음: 7곳 + 2.5곳 + 안전 증원', REAL), ('현실 묶음 + 매달 3곳', dict(REAL, N=3)), ('매니저 5곳', dict(cap=5))):
        print(lab, '|', f(sim(**kw)))
        if lab.startswith('매니저 7곳 + 안전'):
            for sn, k2 in (('스트레스', dict(ch=.03, vplat=37)), ('보수', dict(N=2, ch=.03, vplat=37))): print('  ', sn, '|', f(sim(cap=7, safe_per=40, **k2)))
    print('가격 문턱(매니저 7곳 + 안전 증원, 7년):', {N: need_price(84, N=N, cap=7, safe_per=40) for N in (3, 2.5, 2)})
    print('\n## 사람 서비스 선행안(P200-S) 15년')
    for cap in (5, 6, 7, 10):
        for N in (2, 2.5, 3):
            r = service_only(N, cap=cap, months=180); print(f"매니저 {cap}곳·매달 {N}곳 | {ym(r['be']) if r['be'] else '없음'} / {r['low']}억 / 15년 뒤 {r['n']}곳·{r['op']:,}")
