const {chromium}=require('playwright');
const url=process.argv[2]||'true-rank.tistory.com · 프로필 링크';
const css=`*{box-sizing:border-box;margin:0;padding:0}body{width:1080px;height:1350px;font-family:"Noto Sans CJK KR",sans-serif;word-break:keep-all;}
.c{width:1080px;height:1350px;padding:90px 84px;display:flex;flex-direction:column;position:relative}
.dark{background:#1F4A42;color:#F8F5EE}.light{background:#F8F5EE;color:#242322}
.top{font-size:26px;font-weight:800;letter-spacing:.14em;color:#8FB8AD}.light .top{color:#2F6E63}
h1{font-size:92px;line-height:1.14;font-weight:900;letter-spacing:-.04em;margin-top:70px}
h2{font-size:64px;line-height:1.2;font-weight:900;letter-spacing:-.035em;color:#1F4A42;margin-top:40px}
.sub{font-size:38px;line-height:1.5;font-weight:500;margin-top:44px;color:#DDE8E4}
.row{display:flex;gap:28px;align-items:flex-start;padding:34px 0;border-bottom:2px solid #E3DCCF}
.row:last-child{border-bottom:0}.n{flex:none;width:64px;height:64px;border-radius:50%;background:#2F6E63;color:#fff;font-size:32px;font-weight:900;display:flex;align-items:center;justify-content:center}
.rt b{display:block;font-size:40px;font-weight:900;color:#1F4A42;line-height:1.3}.rt span{display:block;font-size:30px;line-height:1.5;color:#55514B;margin-top:8px}
.list{margin-top:46px}
.big{font-size:180px;font-weight:900;color:#2F6E63;line-height:1;letter-spacing:-.04em}
.foot{position:absolute;left:84px;right:84px;bottom:76px;display:flex;justify-content:space-between;font-size:24px;font-weight:700;color:#8FB8AD}.light .foot{color:#77736D}
.box{margin-top:40px;padding:36px 40px;background:#fff;border:2px solid #E3DCCF;border-radius:28px}
.note{font-size:26px;color:#77736D;line-height:1.6;margin-top:30px}
.pill{display:inline-block;margin-top:56px;padding:22px 36px;border-radius:60px;background:#F8F5EE;color:#1F4A42;font-size:34px;font-weight:900}
`;
const foot=(p)=>`<div class="foot"><span>TRUE RANK · TRUE GUIDE</span><span>${p}/5</span></div>`;
const cards=[
`<div class="c dark"><div class="top">SEASON · SAFETY CHECK</div><h1>선물 사기 전<br>3분,<br>KC·리콜 조회법</h1><div class="sub">장난감·유모차·아기옷은 KC 마크로,<br>리콜은 모델명·바코드로 확인합니다.</div>${foot(1)}</div>`,
`<div class="c light"><div class="top">KC 마크는 3종류</div><h2>어린이제품 KC,<br>세 가지 차이</h2><div class="list">
<div class="row"><div class="n">1</div><div class="rt"><b>안전인증</b><span>제품검사 + 공장심사<br>예) 카시트, 어린이 물놀이기구</span></div></div>
<div class="row"><div class="n">2</div><div class="rt"><b>안전확인</b><span>시험기관 제품검사 후 신고<br>예) 완구, 유모차, 유아용 섬유제품</span></div></div>
<div class="row"><div class="n">3</div><div class="rt"><b>공급자적합성확인</b><span>제조·수입업자가 스스로 확인<br>예) 아동용 섬유제품, 어린이용 가구</span></div></div></div>
<div class="note">출처: 국가기술표준원 어린이제품 안전관리제도 (2026.12.13 확인)</div>${foot(2)}</div>`,
`<div class="c light"><div class="top">리콜 조회 3단계</div><h2>집에 있는 제품도<br>직접 조회해야 압니다</h2><div class="list">
<div class="row"><div class="n">1</div><div class="rt"><b>라벨에서 세 가지</b><span>제품명 · 모델명 · 바코드번호</span></div></div>
<div class="row"><div class="n">2</div><div class="rt"><b>제품안전정보센터</b><span>safetykorea.kr 리콜정보검색<br>국내 · 국외 · 해외직구 탭</span></div></div>
<div class="row"><div class="n">3</div><div class="rt"><b>소비자24로 한 번 더</b><span>consumer.go.kr<br>물티슈는 식약처 의약품안전나라</span></div></div></div>${foot(3)}</div>`,
`<div class="c light"><div class="top">2026.12.03 국가기술표준원</div><h2>겨울용품 829개 중</h2><div class="big" style="margin-top:30px">26개<span style="font-size:60px"> 리콜</span></div>
<div class="box"><div class="rt"><b>어린이제품 15개</b><span>패딩·겨울 장갑·방한 실내복 등 섬유 11개<br>(납·프탈레이트계 가소제 초과, 조임끈 부적합)<br>완구 3개 (붕소·납 초과)</span></div></div>
<div class="box"><div class="rt"><b>해외직구 부적합률 19%</b><span>8월 조사, 국내 유통제품 평균 5%<br>해외직구 제품은 KC인증을 받지 않습니다</span></div></div>${foot(4)}</div>`,
`<div class="c dark"><div class="top">TRUE GUIDE</div><h1 style="font-size:76px">아기용품별<br>조회처·FAQ는<br>블로그에서</h1><div class="sub">욕조·분유포트·물티슈·세제<br>어디서 확인하는지 표로 정리했습니다.<br>리콜 대상이면 사용을 멈추고<br>판매처 안내에 따라 교환·환불받으세요.</div><div><span class="pill">${url}</span></div>${foot(5)}</div>`];
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350}});
for(let i=0;i<5;i++){await p.setContent(`<html><head><style>${css}</style></head><body>${cards[i]}</body></html>`);await p.waitForTimeout(200);
await p.screenshot({path:`/home/claude/out/guide-kc-recall-0${i+1}.jpg`,type:'jpeg',quality:92});}
await b.close();})();
