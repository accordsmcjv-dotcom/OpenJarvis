import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import { LifeContextPanel } from './LifeContextPanel';

describe('Life Context panel', () => {
  it('renders user-controlled create, search, and privacy controls', () => {
    const html = renderToStaticMarkup(<LifeContextPanel />);

    expect(html).toContain('Life Context मध्ये माहिती जतन करा');
    expect(html).toContain('फक्त तुम्ही स्वतः दिलेली माहिती');
    expect(html).toContain('Life Context शोधा');
    expect(html).toContain('माहिती जतन करा');
    expect(html).toContain('सर्व नोंदी');
    expect(html).not.toContain('Chat History मधून माहिती आपोआप');
  });
});
