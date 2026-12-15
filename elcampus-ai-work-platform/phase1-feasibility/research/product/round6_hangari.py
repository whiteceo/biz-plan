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
INFRA = 12.2  # 기술운영팀 초안 6 확정(파일 S3 Standard). 이전 11.8 # 기술운영팀 hangari-infra-ops.md 6장(4GB 3대·객체 저장·스냅샷 7일, 범위 6.5~41.2). 옛 값 20:          # 고객별 AWS Lightsail(white님 2026-12-16): 서울 번들 4GB $23.5·8GB $43.2/월(AWS Price List API 2026-12-16), 앱·AI 2 + 파일 1 + 블록 저장·스냅샷 → 약 11~27만, 기본 20 [가정, 기술운영팀 산정으로 교체 예정]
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

# ==== 라운드 6b: 레드팀 13차·BM 23장 반영 + 사람에 묶이는 일(컨설턴트 계단) + 공용형 전환 기준 (2026-12-16) ====
# 바뀐 기본값: 영업 1곳 350(전담 영업 약 1명, 레드팀), 초과 사용자 0(BM: 제조·건설 사무직 50명 미만 다수), 정착 컨설팅 부착 10%(레드팀),
# 도입·컨설팅·맞춤 개발은 '전환 컨설턴트' 팀이 한다: 1명 월 550, 실가동 15일. 필요 일수 = 도입 3일/곳 + 컨설팅 34일/건 + 맞춤 2일/곳·년.
# 최소 1.5명(레드팀), 이후 필요 일수에 맞춰 0.5명 단위로 늘림(채용은 수요보다 먼저: 다음 달 수요 기준).
C_COST, C_DAYS = 550, 15
D_ONB, D_CONS = 3, 34
def sim2(N=3, price=BASE, seat=0, v=None, ch=M.CH, ch1=M.CH1, sales=350, attach=.10, cd=CUSTOM_D, fixed_add=0,
         prep=0, once=2500, months=180, cmin=1.5, users_tier=None, exit_=EXIT, onb_infra=19):
    v = var(price=price, seat=seat) if v is None else v
    F0 = FIXED + fixed_add
    cum = -(once + (F0 + EXT) * prep); low = cum; co = []; last = 0; op = 0; n = 0; cons = cmin
    for m in range(1, months + 1):
        lost = sum(c * (ch1 if g < 12 else ch) for g, c in co)
        co = [(g + 1, c * (1 - (ch1 if g < 12 else ch))) for g, c in co] + [(0, N)]
        n = sum(c for _, c in co); _, F = stage_of(n); F += F0
        days = N * D_ONB + N * attach * D_CONS / 3 * 3 / 3 + n * cd / 12   # 컨설팅 34일은 3개월에 나눠 들어가므로 월 평균은 신규 × 부착 × 34 / 3 × 3개월 겹침 = N×attach×34/3... 정상상태 근사
        days = N * D_ONB + N * attach * D_CONS + n * cd / 12              # 정상상태 월 필요 일수(겹침 반영 근사)
        cons = max(cmin, math.ceil(days / C_DAYS * 2) / 2)
        rev = n * (price + seat) + N * attach * CONSULT_P + n * cd * DAY_P / 12
        op = rev - n * v - lost * exit_ - F - cons * C_COST - N * (sales + onb_infra)
        cum += op; low = min(low, cum)
        if op < 0: last = m
    be = last + 1 + prep if last < months else None
    return dict(be=be, low=round(-low / 1e4, 1), n=round(n), op=round(op), cons=cons)
f2 = lambda r: f"{ym(r['be']) if r['be'] else '15년 안에 없음'} / {r['low']}억 / {r['n']}곳·{r['op']:,} / 컨설턴트 {r['cons']}명"
STRESS2 = dict(ch=.03, v=var(ai=30, ops=38, seat=0))
if __name__ == '__main__':
    print('\n\n######## 라운드 6b(레드팀 13차·BM 23장 반영) ########')
    print('기본 |', f2(sim2()), '| 스트레스 |', f2(sim2(**STRESS2)), '| 보수(2곳 + 스트레스 + 컨설팅·맞춤 0) |', f2(sim2(N=2, attach=0, cd=0, **STRESS2)))
    for N in (1, 1.5, 2, 2.5, 3, 4):
        print(f'매달 {N}곳 |', f2(sim2(N=N)), '| 보수 묶음', f2(sim2(N=N, attach=0, cd=0, **STRESS2)))
    print('\n민감도(6b 기본)')
    for lab, kw in (('부착 0%', dict(attach=0)), ('부착 30%', dict(attach=.3)), ('맞춤 0', dict(cd=0)), ('영업 150', dict(sales=150)),
                    ('출시 준비 3개월', dict(prep=3)), ('공식 앱 추격 개발 +1명', dict(fixed_add=775)), ('UIX −0.5명·MSP 겹침 제거', dict(fixed_add=-258 - 150)),
                    ('초과 사용자 +10', dict(seat=10)), ('AI 30', dict(v=var(ai=30, seat=0))), ('첫해 해지 5%', dict(ch1=.05)),
                    ('기본료 150(할인)', dict(price=150)), ('기본료 280(정가)', dict(price=280))):
        print(lab, '|', f2(sim2(**kw)))
    # 소형 요금(BM 제안): 20명 120만, 서버 축소(Lightsail 낮음 6.5), AI 포함분 비례 12만 → 원가 8
    vs = var(price=120, seat=0, ai=8, infra=6.5)
    print('\n소형 요금 20명 120만(변동', round(vs, 1), ') |', f2(sim2(price=120, v=vs)), '| 매달 2곳', f2(sim2(N=2, price=120, v=vs)))
    for mix in (.3, .5):
        p_ = (1 - mix) * 200 + mix * 120; v_ = (1 - mix) * var(seat=0) + mix * vs
        print(f'소형 비중 {mix:.0%}(평균 {p_:.0f}만), 매달 3곳 |', f2(sim2(price=p_, v=v_)), '| 매달 4곳', f2(sim2(N=4, price=p_, v=v_)))
    # 공용형 전환 기준: 고객별 서버(인프라 11.8 + 운영 29.1) 대 공용(인프라 약 2 + 운영 약 8 [가정, 기술운영팀 확인 필요]) → 1곳 월 약 31 절감.
    # 전환 일회: 다회사 데이터 분리·격리 시험·이관 = 기술운영 항목(테넌트 분리 2.0 + 인증·권한 1.25 + 이관 1.75 + 보안 0.75)×1.15 ≈ 6.6명·월 × 775 + 모의해킹 700
    once_mt = 6.6 * 775 + 700; save = 11.8 + 29.1 - 10
    print(f'\n공용형 전환: 일회 {once_mt:,.0f}만, 1곳 월 절감 {save:.1f}만 → 12개월 안 회수에 필요한 고객 {once_mt / save / 12:.0f}곳, 24개월 {once_mt / save / 24:.0f}곳')
    for k in (30, 50, 80, 120):
        print(f'  고객 {k}곳: 고객별 서버 운영 인력 약 {k * 29.1 / 775:.1f}명(운영 29.1만 ÷ 엔지니어 775만), 공용이면 약 {k * 8 / 775:.1f}명')

# ==== 라운드 6c: 고객 유형 구성비 (white님 2026-12-16: 컨설팅은 필수가 아니다) ====
# 유형 A 이용료만 / B 기본 교육 + 이용료 / C 정착 컨설팅 포함.
# B 교육 = 사이트 교육 단품: 전 직원 회당 150(30명까지) × 2회 + 관리자 80 = 380 [가정: 50명 기준 조합], 강사·준비 3일.
# 맞춤 개발 일수(연): A 0, B 1, C 2 [가정: white님 "커스텀은 교육·컨설팅에서 이어진다"].
EDU_P, EDU_D = 380, 3
CD_T = dict(A=0, B=1, C=2)
def sim3(mix=(1, 0, 0), N=3, price=BASE, v=None, ch=M.CH, ch1=M.CH1, sales=350, cmin=1.5, months=180, once=2500):
    a, b, c = mix
    v = var(price=price, seat=0) if v is None else v
    cd = a * CD_T['A'] + b * CD_T['B'] + c * CD_T['C']
    cum = -once; low = cum; co = []; last = 0; op = 0; n = 0; cons = cmin
    for m in range(1, months + 1):
        lost = sum(k * (ch1 if g < 12 else ch) for g, k in co)
        co = [(g + 1, k * (1 - (ch1 if g < 12 else ch))) for g, k in co] + [(0, N)]
        n = sum(k for _, k in co); _, F = stage_of(n); F += FIXED
        days = N * D_ONB + N * b * EDU_D + N * c * D_CONS + n * cd / 12
        cons = max(cmin, math.ceil(days / C_DAYS * 2) / 2)
        rev = n * price + N * b * EDU_P + N * c * CONSULT_P + n * cd * DAY_P / 12
        op = rev - n * v - lost * EXIT - F - cons * C_COST - N * (sales + 19)
        cum += op; low = min(low, cum)
        if op < 0: last = m
    be = last + 1 if last < months else None
    return dict(be=be, low=round(-low / 1e4, 1), n=round(n), op=round(op), cons=cons)
if __name__ == '__main__':
    print('\n\n######## 라운드 6c: 고객 유형 구성비(A 이용료만 / B 교육+이용료 / C 컨설팅 포함) ########')
    S = dict(ch=.03, v=var(ai=30, ops=38, seat=0))
    for lab, mx in (('A 100%(이용료만)', (1, 0, 0)), ('A 50 / B 50 [기본선, 컨설팅 0]', (.5, .5, 0)), ('B 100%', (0, 1, 0)),
                    ('A 40 / B 40 / C 20', (.4, .4, .2)), ('A 30 / B 40 / C 30', (.3, .4, .3))):
        print(lab, '| 3곳', f2(sim3(mx)), '| 2곳', f2(sim3(mx, N=2)), '| 3곳 스트레스', f2(sim3(mx, **S)), '| 2곳 스트레스', f2(sim3(mx, N=2, **S)))
    print('기본선 민감도: 컨설턴트 최소 1명', f2(sim3((.5, .5, 0), cmin=1)), '| 영업 150', f2(sim3((.5, .5, 0), sales=150)),
          '| 정가 280', f2(sim3((.5, .5, 0), price=280)), '| 매달 1.5곳', f2(sim3((.5, .5, 0), N=1.5)))
