# 항아리(HANGARI) BM·재무 독립 계산(BM 개발, 2026-12-16). 상품기획팀 round6_hangari.py와 따로 짰다(입력·루프 모두).
# 단위 만 원/월, 부가세 별도. 판정 규칙은 통일 기준 v3(baseline-assumptions.md 6장): 사내 인력 포함 지속 월 흑자, 착수 후,
# 첫해 해지 3.5%·이후 2%, 영업 150/곳, 관리 묶음 660, 대손 1%, 실질 기준, 15년.
# white님 답(2026-12-16): 항아리는 우리가 팔 상품, 개발 완료, 요금은 사이트 기준, 서버는 고객마다 AWS Lightsail.
import sys, os; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'product'))
from target import DEV, UX, PM, STAGE, ym
MGMT = 660; BAD = .01; DAY = 37      # 컨설턴트·개발 사내 일 원가(기술운영팀 G3 값)
FIX_S1 = STAGE[1][1]                                             # Stage 1 조직 3,473.5 = 개발 2.0 + UIX 1.0 + PM + 기타 797.5
TECH_FIX = 600    # 기술운영팀 hangari-infra-ops.md 6장 초안 2: 운영·보안 0.5명 388 + 도구 70 + 외부 점검 42 + 당직 수당 100 (ISMS 없음)
CONS_TEAM = 1.5 * 550  # 도입·교육 컨설턴트 상시 1.5명(월 550, 상품 스레드 6b·레드팀 13차: 수요보다 먼저 채용). 도입 3일·교육 3일은 이 안에서 처리
FIX = FIX_S1 + MGMT + TECH_FIX + CONS_TEAM                      # + 관리 묶음 + 기술운영 고정 + 컨설턴트 팀
BASE = dict(
    fee=200,          # 기본료(12개월 특가, 사이트). 정가 280
    seat=0,           # 초과 사용자 매출. 기본 0: 제조·건설 30~99인은 사무직이 50명 미만인 곳이 대부분 [가정]. 민감도 10
    ai_cost=20,       # 포함 AI 30만 원어치 중 평균 2/3 사용 [가정], 스트레스 30
    ai_over=0,        # 초과 AI 매출(실사용 +15%)의 공헌. 기본 0
    infra=12.2,       # Lightsail 서울 3대(앱·파일·예비, 예비 자동 전환) + 파일 S3(기술운영팀 초안 6, 공식 가격 파일 신뢰 5). 500GB 가득 13.0, 범위 6.5~41.2
    ops=29.1,         # 1곳 월 운영(기술운영팀 초안 2: 자동화 + 커스텀 고객 30% 27.6 + 도구 1 + 문자·도메인 0.5). 범위 16.5(같은 버전)~37.8(커스텀 50%)
    support=12,       # 고객 지원(v3)
    sla=0,            # SLA 보상 기대값(월). 기술운영팀 8장: 99.5%, 보상 상한 월 이용료 25~50% → 1곳 연 1회 위반·25% 보상이면 약 4.2 [가정]
    onb=19,           # 서버 개설 19(자동화, 수작업 74, 기술운영팀). 조직도·권한·관리자 설정(3일)은 컨설턴트 팀이 맡음
    exit=28,          # 해지 1곳 반출·파기(자동화 28, 수작업 56, 기술운영팀)
    sales=350,        # 별도 영업(제21조 분리). v3 150에 전담 영업 몫을 더한 상품 스레드 6b 값과 통일, 민감도 150
    attach=0,         # 정착 컨설팅(유형 C) 비중. white님 2026-12-16 "컨설팅은 필수가 아님" → 기본선 0, 민감도 20~30%
    edu=.5,           # 기본 교육 + 이용료(유형 B) 비중. 나머지는 이용료만(유형 A). 상품 스레드 기본선 A 50 / B 50과 같음
    edu_p=380, edu_days=0,   # 교육 원가는 컨설턴트 팀 안(상시 1.5명). 팀 밖으로 보면 3일   # 교육 단품 조합(전 직원 150 × 2회 + 관리자 80, 사이트) / 강사·준비 3일 [가정, 상품 스레드]
    cons_p=2800, cons_days=30,   # 12주 × 주 2.5일 [가정]
    custom_days=None, # 고객 1곳 연간 맞춤 개발 일수. None이면 유형별 A 0·B 1·C 2일 평균(white님: 맞춤은 교육·컨설팅에서 이어짐) [가정]. 1일 80만 원(사이트)
    custom_p=80,
    prep=0,           # 출시 전 남은 개발: 기본 0, 범위 0~1.5개월(기술운영팀 초안 3, white님 확인: 관리 도구 있음). 초안 2는 4~7개월
                      # 이미 있으면 0. 이 기간 고정비(사내 인력 포함)를 그대로 낸다
    prep_once=2500,   # 출시 전 보안 점검·약관 1,800 + 격리 모의해킹 700(상품기획팀·기술운영 5장)
    N=3, ch1=.035, ch=.02, fix=FIX)
def cdays(p): return p['custom_days'] if p['custom_days'] is not None else p['edu'] * 1 + p['attach'] * 2
def unit(p):
    rev = p['fee'] + p['seat'] + p['ai_over']
    var = p['ai_cost'] + p['infra'] + p['ops'] + p['support'] + p['sla'] + rev * BAD
    cust = cdays(p) * (p['custom_p'] - DAY) / 12          # 맞춤 개발 월평균 공헌(대손 무시)
    return rev, var, cust
def sim(**kw):
    p = dict(BASE, **kw); rev, var, cust = unit(p)
    cons = p['attach'] * (p['cons_p'] * (1 - BAD) - p['cons_days'] * DAY) + p['edu'] * (p['edu_p'] * (1 - BAD) - p['edu_days'] * DAY)   # 신규 1곳당 컨설팅·교육 기대 공헌
    cum = -(p['prep_once'] + p['fix'] * p['prep']); low = cum; ages = []; neg = 0; N = p['N']
    for m in range(1, 181):
        lost = sum(c * (p['ch1'] if k < 12 else p['ch']) for k, c in enumerate(ages))
        ages = [N] + [c * (1 - (p['ch1'] if k < 12 else p['ch'])) for k, c in enumerate(ages)]
        n = sum(ages); F = p['fix'] + (STAGE[2][1] - FIX_S1 if n > 200 else 0)
        op = n * (rev - var + cust) - F - N * (p['onb'] + p['sales']) + N * cons - lost * p['exit']
        cum += op; low = min(low, cum)
        if op < 0: neg = m
    be = neg + 1 + p['prep'] if neg < 180 else None
    return be, round(-low / 1e4, 1), round(n), round(op), rev
def f(r): return f"{ym(r[0]) if r[0] else '15년 안에 없음'} / {r[1]}억 / 15년 뒤 {r[2]}곳·월 {r[3]:,}"
OK = lambda r: r[0] is not None and r[0] <= 84 and r[1] <= 20
def mix(**kw):
    """15년째 해(정상상태 근사) 연 매출 구성: 구독, 맞춤, 정착 컨설팅(교육 포함)."""
    p = dict(BASE, **kw); rev, _, _ = unit(p); N = p['N']; ages = []
    for m in range(180): ages = [N] + [c * (1 - (p['ch1'] if k < 12 else p['ch'])) for k, c in enumerate(ages)]
    n = sum(ages); sub = n * rev * 12; cus = n * cdays(p) * p['custom_p']; con = N * 12 * p['attach'] * p['cons_p']; edu = N * 12 * p['edu'] * p['edu_p']
    t = sub + cus + con + edu; return round(n), {k: f"{v/1e4:.1f}억({v/t:.0%})" for k, v in (('구독', sub), ('맞춤', cus), ('정착 컨설팅', con), ('교육', edu))}
if __name__ == '__main__':
    rev, var, cust = unit(BASE)
    print(f'월 고정 {FIX:,.0f} | 1곳 월 매출 {rev} 변동 {var:.1f} 공헌 {rev-var:.1f}(매출총이익률 {(rev-var)/rev:.0%}) + 맞춤 {cust:.1f}',
          f'| 신규 1곳 정착 컨설팅 기대 공헌 {BASE["attach"]*(BASE["cons_p"]*.99-BASE["cons_days"]*DAY):.0f}',
          f'| 손익분기 유지 고객 ≈ {FIX/(rev-var+cust):.0f}곳')
    sc = {'기본': {}, '스트레스(이후 해지 3%, AI 30, 운영 커스텀 50% 37.8)': dict(ch=.03, ai_cost=30, ops=37.8),
          '보수(스트레스 + 매달 2곳, 이용료만)': dict(ch=.03, ai_cost=30, ops=37.8, N=2, attach=0, edu=0, custom_days=0)}
    for k, kw in sc.items(): r = sim(**kw); print(k, '|', f(r), '| 판정 기준', '통과' if OK(r) else '미달')
    print('\n매달 신규'); [print(' ', N, f(sim(N=N))) for N in (1, 1.5, 2, 2.5, 3, 4)]
    print('\n민감도(기본에서 하나씩)')
    for lab, kw in [('정가 280', dict(fee=280)), ('기본료 150', dict(fee=150)), ('초과 사용자 +10', dict(seat=10)),
                    ('이용료만 100%', dict(edu=0)), ('교육+이용료 100%', dict(edu=1)), ('A 40 / B 40 / C 20', dict(edu=.4, attach=.2)), ('A 30 / B 40 / C 30', dict(edu=.4, attach=.3)), ('맞춤 0일', dict(custom_days=0)), ('맞춤 5일(옛 기본)', dict(custom_days=5)), ('옛 기본(컨설팅 20%·맞춤 5일·교육 0)', dict(attach=.2, custom_days=5, edu=0)), ('조직 가볍게(컨설턴트 상시 0, 도입 119·교육 3일 변동, 영업 150) = 초안 16 방식', dict(fix=FIX - CONS_TEAM, onb=119, edu_days=3, sales=150)), ('영업 150', dict(sales=150)),
                    ('Lightsail 6.5', dict(infra=6.5)), ('Lightsail 41.2', dict(infra=41.2)), ('운영 같은 버전 16.5', dict(ops=16.5)), ('운영 커스텀 50% 37.8', dict(ops=37.8)), ('운영 도구 없이 출시(준비 0, 운영 +24, 개설 74·해지 56)', dict(prep=0, ops=29.1+24, onb=174, exit=56)),
                    ('AI 30', dict(ai_cost=30)), ('도입 350(무료 체험 손실 포함 근사)', dict(onb=350)), ('영업 200', dict(sales=200)), ('SLA 보상 연 1회 25%(4.2)', dict(sla=4.2)), ('개인정보 배상책임보험 +100(견적 전)', dict(fix=FIX + 100)), ('보험 +300', dict(fix=FIX + 300)), ('SLA 보상 연 2회 50%(16.7)', dict(sla=16.7)),
                    ('첫해 해지 2%', dict(ch1=.02)), ('첫해 해지 5%', dict(ch1=.05)), ('이후 해지 3%', dict(ch=.03)),
                    ('출시 준비 2개월', dict(prep=2)), ('출시 준비 5개월(초안 2)', dict(prep=5)), ('운영·보안 +0.5명', dict(fix=FIX + .5 * DEV))]:
        print(f'  {lab}: {f(sim(**kw))}')
    print('  기본료 120:', f(sim(fee=120)), '| 140:', f(sim(fee=140)))
    print('\n7년 안 + 최대 적자 20억 이하 기본료 문턱')
    for N in (3, 2, 1.5):
        for kw in ({}, dict(attach=0, edu=0, custom_days=0)):
            x = next((fee for fee in range(50, 400) if OK(sim(fee=fee, N=N, **kw))), None); print(f'  매달 {N}곳{" (이용료만)" if kw else ""}: {x}만 원')
    print('\n매출 구성(15년째 해)', mix(), '| A30/B40/C30', mix(edu=.4, attach=.3))
