// Grader for llm-rubric assertions, calling the Anthropic Messages API directly.
// The installed promptfoo sends `temperature`, which current Claude models
// reject, so its built-in Anthropic provider cannot be used as the grader.
// Needs ANTHROPIC_API_KEY in the environment. GRADER_MODEL overrides the model.
const MODEL = process.env.GRADER_MODEL || 'claude-sonnet-5-6';

module.exports = class AnthropicGrader {
  id() {
    return `anthropic-grader:${MODEL}`;
  }

  async callApi(prompt) {
    let messages;
    let system;
    try {
      const parsed = JSON.parse(prompt);
      const list = Array.isArray(parsed) ? parsed : [parsed];
      system = list.filter((m) => m.role === 'system').map((m) => m.content).join('\n\n') || undefined;
      messages = list.filter((m) => m.role !== 'system').map((m) => ({ role: m.role, content: m.content }));
    } catch {
      messages = [{ role: 'user', content: prompt }];
    }
    for (let attempt = 0; ; attempt += 1) {
      const res = await fetch('https://api.anthropic.com/v1/messages', {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'x-api-key': process.env.ANTHROPIC_API_KEY || '',
          'anthropic-version': '2023-06-01',
        },
        body: JSON.stringify({ model: MODEL, max_tokens: 1024, system, messages }),
      });
      if ((res.status === 429 || res.status >= 500) && attempt < 5) {
        await new Promise((r) => setTimeout(r, 2000 * 2 ** attempt));
        continue;
      }
      const data = await res.json();
      if (!res.ok) return { error: `Grader API error ${res.status}: ${JSON.stringify(data.error || data)}` };
      const text = (data.content || []).filter((b) => b.type === 'text').map((b) => b.text).join('');
      const u = data.usage || {};
      return {
        output: text,
        tokenUsage: { prompt: u.input_tokens, completion: u.output_tokens, total: (u.input_tokens || 0) + (u.output_tokens || 0) },
      };
    }
  }
};
