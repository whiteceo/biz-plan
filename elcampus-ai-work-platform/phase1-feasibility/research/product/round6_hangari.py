# 라운드 6: 항아리(HANGARI) 요금 구조로 다시 계산. 단위 만 원/월, 부가세 별도.
# 자료: white님 제공 HANGARI 제안서 PDF + hangari.project-lms.co.kr 견적 페이지(2026-12-16 조회).
# 요금: 기본료 월 200(12개월 특가, 재계약 유지, 정가 280) = 사용자 50명 + AI 월 30만 원어치 + 고객사 전용 서버 3대 + 구축비 0.
#       초과 사용자 1인 월 2, AI 실사용 + 15%, 저장 100GB 월 3. 정착 컨설팅 12주 2,800(선택).
# 기준: baseline-assumptions.md 6장(v3) — 매달 3곳, 첫해 해지 3.5%·이후 2%, 관리 묶음 660, 영업 150, 사내 인력 포함 지속 월 흑자.
# 기준 가정과 다른 값은 표시: 도입(전용 서버 개설 포함 300), 정착 컨설팅 공헌.
import sys, os, math
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', 'unified'))
import model_v3 as M
from target import CAPEX_BASE, DEV_MONTHS, EXT, stage_of, ym

BASE = 200          # 12개월 특가(사이트)
SEAT = 10           # 초과 사용자 매출 [가정]: 50~99인 비중 39%(전국) × 평균 20명 초과 × 사용률 70% × 2만 ≈ 11
AI = 20             # 고객 1곳 AI 원가 [가정]: 포함분 30만 원 중 평균 사용 2/3. 초과분은 +15%로 받으므로 순원가 상한 30
INFRA = 11.8  # 기술운영팀 hangari-infra-ops.md 6장(4GB 3대·객체 저장·스냅샷 7일, 범위 6.5~41.2). 옛 값 20:          # 고객별 AWS Lightsail(white님 2026-12-16): 서울 번들 4GB $23.5·8GB $43.2/월(AWS Price List API 2026-12-16), 앱·AI 2 + 파일 1 + 블록 저장·스냅샷 → 약 11~27만, 기본 20 [가정, 기술운영팀 산정으로 교체 예정]
OPS = 27.6 + 1.0 + 0.5   # 기술운영팀 초안 2(레드팀 12차): 자동화 + 커스텀 고객 30% + 도구 + 문자·도메인. 커스텀 50%면 약 38. 옛 값 14.5+1
OPS_MANUAL = 38.7 + 1.0
EXIT, EXIT_MANUAL = 28, 56   # 해지 일회(반출·파기), 기술운영팀
FIXED = 600 + M.MGMT   # 기술운영팀 초안 2: 당직 수당 100 추가   # 기술운영팀 고정(운영·보안 0.5명 + 도구 + 외부 점검) + 관리 묶음 660(기준 v3)
SUPPORT = 12        # 고객 지원(검토 문서 3장, 기준 v3)
ONB = 19 + 100      # 개설 19(자동화, 수작업 74, 기술운영팀) + 도입(조직도·권한·관리자 설정) 100(기준 v3)
ONB_MANUAL = 74 + 100
CONSULT_P, CONSULT_COST, ATTACH = 2800, 1230, .30   # 정착 컨설팅: 원가 약 34일 × 35만 + 4주 연장 위험 기대값 [가정], 부착률 30% [가정, 근거 없음]
SALES = M.SALES     # 150
CUSTOM_D, DAY_P, DAY_C = 2, 80, 37   # 맞춤 개발: 1곳 연 2일 [가정] × 1일 80만(견적 페이지), 원가 엔지니어 일 37만

def var(ai=AI, infra=INFRA, ops=OPS, price=BASE, seat=SEAT):
    return infra + ai + ops + SUPPORT + (price + seat) * M.BAD
def cust(d=None): d = CUSTOM_D if d is None else d; return d * (DAY_P - DAY_C) / 12   # 맞춤 개발 월 공헌

def plan(dev=0, case='기본', reuse=True, once=2500):
    # 플랫폼: 기술운영팀 T3(세 그레이드, 독립 스택·ISMS 포함) 비용에서 안전 전문가 300을 뺀다(항아리에 안전 기록 없음).
    p = M.plan_G(case, step=False); p = dict(p); p['add_fixed'] = FIXED * {'기본': 1, '낮음': .85, '높음': 1.3}[case]; p['add_dev'] = dev
    p['capex'] = 0 if reuse else CAPEX_BASE      # reuse=True: 사내 운영 버전을 고쳐 쓰므로 업무 플랫폼 기본 개발(9개월) 투자 없음 [가정]
    p['dm'] = dev if reuse else DEV_MONTHS + dev
    if reuse: p['add_once'] = once   # 개발 완료(white님 2026-12-16): 출시 전에는 보안 점검·약관 1,800 + 모의해킹 700만 [가정]. ISMS는 의무 아님
    return p

def sim(N=3, price=BASE, seat=SEAT, v=None, ch=M.CH, ch1=M.CH1, onb=ONB, sales=SALES, attach=ATTACH, p=None, months=180, cd=None, exit_=EXIT):
    p = p or plan(); v = var(price=price, seat=seat) if v is None else v
    cum = -(p['capex'] + p['add_once'] + (p['add_fixed'] + EXT) * p['add_dev']); low = cum
    co = []; last = 0; op = 0
    for m in range(1, months + 1):
        lost = sum(c * (ch1 if g < 12 else ch) for g, c in co)
        co = [(g + 1, c * (1 - (ch1 if g < 12 else ch))) for g, c in co] + [(0, N)]
        n = sum(c for _, c in co); _, F = stage_of(n); F += p['add_fixed']
        op = n * (price + seat - v + cust(cd)) - lost * exit_ - F - N * (onb + sales) + N * attach * (CONSULT_P - CONSULT_COST)
        cum += op; low = min(low, cum)
        if op < 0: last = m
    be = last + 1 + p['dm'] if last < months else None
    return dict(be=be, low=round(-low / 1e4, 1), n=round(n), op=round(op))
f = lambda r: f"{ym(r['be']) if r['be'] else '15년 안에 없음'} / {r['low']}억 / {r['n']}곳·{r['op']:,}"
def need(target, **kw):
    for pr in range(100, 500):
        r = sim(price=pr, v=None, **kw)
        if r['be'] and r['be'] <= target: return pr

STRESS = dict(ch=.03, v=var(ai=30, ops=38))   # 커스텀 고객 50%
MANUAL = dict(v=var(ops=OPS_MANUAL), onb=ONB_MANUAL, exit_=EXIT_MANUAL)
if __name__ == '__main__':
    print('고객 1곳 월: 매출', BASE + SEAT, '+ 맞춤', round(CUSTOM_D * DAY_P / 12, 1), '변동비', round(var(), 1), '공헌', round(BASE + SEAT - var() + cust(), 1),
          '| 매출총이익률(맞춤 제외)', f"{(BASE + SEAT - var()) / (BASE + SEAT):.0%}", '| 정착 컨설팅 1건 공헌', CONSULT_P - CONSULT_COST)
    P = plan()
    print('\n## 개발 완료(white님 확인) | 기본 | 스트레스(이후 해지 3%, AI 30, 운영 1일) | 보수(+매달 2곳)')
    print('항아리(H) |', f(sim(p=P)), '|', f(sim(p=P, **STRESS)), '|', f(sim(p=P, N=2, **STRESS)))
    print('운영 도구 없음 → 출시 전 6개월 개발(4~7개월, 6.5~12명·월) |', f(sim(p=plan(6))), '|', f(sim(p=plan(6), **STRESS)), '|', f(sim(p=plan(6), N=2, **STRESS)))
    print('운영 도구 없이 출시(수작업 운영) |', f(sim(p=P, **MANUAL)), '|', f(sim(p=P, ch=.03, v=var(ai=30, ops=48.4 + 1.5), onb=ONB_MANUAL, exit_=EXIT_MANUAL)))
    print('\n## 매달 신규')
    for N in (1, 1.5, 2, 2.5, 3, 4): print(N, '|', f(sim(N=N, p=P)), '| 스트레스', f(sim(N=N, p=P, **STRESS)))
    print('\n## 민감도(기본)')
    for lab, kw in (('정가 280', dict(price=280)), ('컨설팅 부착 0%', dict(attach=0)), ('컨설팅 부착 60%', dict(attach=.6)),
                    ('맞춤 개발 0일', dict(cd=0)), ('맞춤 개발 6일', dict(cd=6)),
                    ('초과 사용자 매출 0', dict(seat=0)), ('AI 원가 30', dict(v=var(ai=30))), ('Lightsail 41.2', dict(v=var(infra=41.2))),
                    ('버전 갈라진 고객 운영 71', dict(v=var(ops=71))), ('영업 200', dict(sales=200)), ('첫해 해지 5%', dict(ch1=.05)),
                    ('플랫폼 고정 높음', dict(p=plan(case='높음'))), ('컨설팅 0% + 맞춤 0 + 사용자 0', dict(attach=0, cd=0, seat=0)),
                    ('위 + 매달 2곳', dict(attach=0, cd=0, seat=0, N=2))):
        print(lab, '|', f(sim(**({'p': P} | kw))))
    print('\n## 7년·3년 안 흑자 기본료 문턱(매달 3곳 / 2곳, 컨설팅·맞춤 포함 / 제외)')
    for N in (3, 2): print(N, need(84, N=N, p=P), need(36, N=N, p=P), '| 제외', need(84, N=N, p=P, attach=0, cd=0, seat=0), need(36, N=N, p=P, attach=0, cd=0, seat=0))
