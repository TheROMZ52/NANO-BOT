# Privacy and Group Response Policy

Nano AI may process messages to generate responses. Group-wide message processing must be transparent and controlled.

## Group activation

- Smart group mode is off until explicitly enabled by an authorized group administrator.
- Explain to group members that eligible messages may be processed by Nano AI and sent to the configured AI provider.
- Provide a clear way for administrators to disable the feature.
- Respect platform permissions and delivery settings. Do not bypass platform restrictions or use hidden collection methods.

## Data minimization

- Process only fields needed to determine relevance and generate the requested response.
- Avoid storing every group message indefinitely.
- Keep a configurable short history window.
- Store long-term memory only when useful and appropriate.
- Never store passwords, access tokens, API keys, or other authentication secrets.

## Isolation

- Private conversation history must never be included in group context.
- Group context must be scoped to its own chat.
- User memory must be scoped to the correct Rubika account ID across that account's chats.
- Account memory has two visibility levels: `private` and `shared`.
- Only low-sensitivity profile facts explicitly classified as `shared` may be added to group prompts; private memories and private chat history stay excluded.
- Explicit natural-language remember requests may be stored automatically. Sensitive or unclassified facts default to private.
- A group reply activates Nano AI only when the replied-to message is confirmed as a message sent by Nano AI.
- Database queries must enforce ownership and chat boundaries.

## User controls

Provide commands or equivalent controls to:

- View a concise summary of stored memory.
- Reset personal memory.
- Request deletion of stored personal data.
- Disable optional memory features where supported.

## Logging

Logs should record operational metadata such as event IDs, timestamps, status, and error categories. Message content and secrets should be excluded or redacted by default.

## External processing

When OpenRouter is used, message content included in a model request is transmitted to that external provider. The deployment owner must review the provider's current privacy and data handling terms and disclose this processing to users.
