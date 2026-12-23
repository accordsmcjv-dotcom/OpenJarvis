# Agent Channels & Safe Tool Integration

## सुरक्षा नियम
- Tool policy चा default नेहमी `deny` असतो. स्पष्ट allowlist नसलेले Tool चालू मानले जात नाही.
- संवेदनशील Tool ला allowlist मध्ये घातले तरी `approval_required_tools` मध्ये असल्यास वापरकर्त्याची स्पष्ट मंजुरी मिळेपर्यंत ते थांबते.
- Policy helper फक्त परवानगी ठरवतो; तो स्वतः Tool चालवत नाही.
- Telegram संदेशासाठी Channel enabled असणे, अचूक Chat ID आणि `allowed_user_ids` मधील पाठवणाऱ्याचा ID तिन्ही आवश्यक आहेत.
- जुने किंवा अपूर्ण Channel bindings sender allowlist नसल्यास संदेश स्वीकारणार नाहीत. आधी sender ID स्पष्टपणे जोडा.
- कोणताही wildcard sender, सर्वांसाठी खुला fallback किंवा स्वयंचलित बाह्य कृती नाही.

## Agent Tool Policy API
`GET /v1/managed-agents/{agent_id}/tool-policy` — सध्याचे धोरण वाचा.
`PATCH /v1/managed-agents/{agent_id}/tool-policy` — धोरण बदला.

उदाहरण:
```json
{
  "default": "deny",
  "allowed_tools": ["get_current_time", "get_system_info"],
  "approval_required_tools": []
}
```

संवेदनशील कृतीसाठी:
```json
{
  "default": "deny",
  "allowed_tools": ["open_android_app"],
  "approval_required_tools": ["open_android_app"]
}
```

## Telegram Channel
Binding config मध्ये `enabled: true`, अचूक `chat_id` आणि `allowed_user_ids: ["<Telegram sender ID>"]` द्या. फक्त यादीतील sender चे संदेश त्या Agent कडे जातील.

## मर्यादा
ही आवृत्ती policy व sender authorization तयार करते आणि API द्वारे व्यवस्थापित करते. Agent Gemini run मध्ये मनमानी tools चालवत नाही. प्रत्यक्ष Tool dispatch साठी स्वतंत्र executor integration आणि प्रत्येक side-effect साठी approval lifecycle आवश्यक आहे; हा बदल तसा दावा करत नाही.

## CI तपासणी
- या feature branch वरील push आणि `feature/smart-clipboard-assistant` ला उघडलेल्या Pull Request वर Quality Checks चालणे अपेक्षित आहे.
- CI run न दिसल्यास त्याला PASS समजू नये; GitHub Actions मधील trigger किंवा repository permission तपासणे आवश्यक आहे.
