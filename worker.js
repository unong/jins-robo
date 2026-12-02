// 로봇 기지 공부방 — 선택 사항: Claude API 중계 서버 (Cloudflare Workers용)
// API 키를 아이패드에 두지 않고 이 서버에만 보관하고 싶을 때 씁니다.
//
// Cloudflare 대시보드 > Workers에서 새 Worker를 만들고 이 코드를 붙여 넣은 뒤,
// Settings > Variables 에 아래 세 값을 넣으세요. (API 키는 'Secret'으로)
//   ANTHROPIC_API_KEY : Claude 콘솔에서 만든 이 앱 전용 키
//   APP_TOKEN         : 아무 긴 문자열 (앱 설정의 '앱 토큰' 칸에 같은 값을 넣음)
//   ALLOWED_ORIGIN    : 앱이 올라간 주소, 예) https://robot-base.netlify.app  (끝에 / 없이)

const MAX_TOKENS = 3000;

export default {
  async fetch(req, env) {
    const origin = req.headers.get('Origin') || '';
    const allowed = env.ALLOWED_ORIGIN || '';
    const cors = {
      'Access-Control-Allow-Origin': allowed || '*',
      'Access-Control-Allow-Methods': 'POST, OPTIONS',
      'Access-Control-Allow-Headers': 'content-type, x-app-token',
      'Vary': 'Origin',
    };
    if (req.method === 'OPTIONS') return new Response(null, { headers: cors });
    if (req.method !== 'POST') return json({ error: { message: 'POST만 받아요' } }, 405, cors);
    if (allowed && origin !== allowed) return json({ error: { message: '허용되지 않은 주소예요' } }, 403, cors);
    if (env.APP_TOKEN && req.headers.get('x-app-token') !== env.APP_TOKEN) {
      return json({ error: { message: '앱 토큰이 맞지 않아요' } }, 403, cors);
    }

    let body;
    try { body = await req.json(); } catch { return json({ error: { message: '요청 형식이 잘못됐어요' } }, 400, cors); }
    if (typeof body.model !== 'string' || !body.model.startsWith('claude-')) {
      return json({ error: { message: '모델 이름이 잘못됐어요' } }, 400, cors);
    }
    body.max_tokens = Math.min(Number(body.max_tokens) || 600, MAX_TOKENS);
    delete body.stream;

    const r = await fetch('https://api.anthropic.com/v1/messages', {
      method: 'POST',
      headers: {
        'content-type': 'application/json',
        'x-api-key': env.ANTHROPIC_API_KEY,
        'anthropic-version': '2023-06-01',
      },
      body: JSON.stringify(body),
    });
    return new Response(r.body, { status: r.status, headers: { ...cors, 'content-type': 'application/json' } });
  },
};

function json(obj, status, headers) {
  return new Response(JSON.stringify(obj), { status, headers: { ...headers, 'content-type': 'application/json' } });
}
