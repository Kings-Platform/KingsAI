---
name: whatsapp-web
description: How to find a contact and send a message on WhatsApp Web (or WhatsApp Business Web) through the Claude in Chrome extension — picking the right browser profile, opening a chat by number or by saved contact name, typing a multi-paragraph message, checking it before sending, and what never to do. Use before ANY WhatsApp action in any workflow, and when the user says "send this on WhatsApp", "message X on WhatsApp", "open the WhatsApp chat with", "find X on WhatsApp", "manda no WhatsApp", "manda mensagem pro". The user's own setup (which browser profile holds which WhatsApp account, which accounts the AI may use) lives in their personal notes, not here.
---

# WhatsApp Web

Mechanics only. **Which** account and **whether** to send are the user's: their personal notes say
which browser profile holds which WhatsApp account and which one the AI may use, and every message
goes out only after the user approved that exact text (or it is a row the user approved in a
scheduled-tasks table). "Write it yourself and send, no need to show me" does not waive this: a
message can't be unsent, so draft it, show it, and wait for the ok on that text.

## 1. Pick the browser

WhatsApp Web stays logged in per Chrome profile, and the extension can be connected to more than
one profile at a time. Call `list_connected_browsers`, tell them apart by the tabs each shows (a
`web.whatsapp.com` tab titled "WhatsApp" or "WhatsApp Business"), and `select_browser` the one the
user's notes name. **Switch back** to the previous browser as soon as the message is sent: other
agents of the session open their tabs in whichever browser is selected.

Use the WhatsApp tab already open in that profile, or open `https://web.whatsapp.com/` in a new tab
of that profile. A QR code instead of the chat list → the account isn't linked in that profile:
stop and tell the user; never try to link it.

## 2. Open the chat

| You have | Do |
|---|---|
| A phone number | Open `https://web.whatsapp.com/send?phone=<country code + area code + number, digits only>` (e.g. `5511912345678`). The chat opens by itself, even for a number that isn't a saved contact |
| A saved contact name | Click the search box ("Search or start a new chat" / "Pesquisar ou começar uma nova conversa"), type the name, and open the result **under Contacts / Contatos** whose name matches **exactly**. None, or more than one exact match → don't guess: stop and ask |

Check the chat header shows the expected name or number before typing anything. **Opening a chat
marks its messages as read**: open only the chat you are writing in; to look someone up without
opening, type the name in the search box, read the results, then press Escape.

## 3. Type the message

- Click the message box ("Type a message" / "Digite uma mensagem") of the open chat.
- Type paragraph by paragraph. A line break inside the message is **shift+Enter**; a plain Enter
  sends whatever is in the box.
- Paste the text exactly as approved: no rewording, no added greeting, no emojis the user didn't
  write.
- Before sending, zoom (screenshot of the composer) and compare with the approved text. Anything
  different → clear the box and type it again.

## 4. Send and confirm

Press Enter (or the send button), then check the message appears in the chat with the sent tick.
Report the time it went out. Switch back to the previous browser (step 1).

## What this skill never does

- Send a message whose text the user hasn't approved, or to a recipient they didn't name
- Use a WhatsApp account the user's notes don't allow
- Open chats it isn't writing in, or read conversations it wasn't asked to read
- Link a device, scan a QR code, or change WhatsApp settings
- Reply on its own to answers that arrive in the chat
