-- Gmail als ganzes Postfach (Entscheidung 042): Zum Antworten braucht eine Mail ihre Kennung aus dem Kopf (Message-ID).
-- Gmail-Mails erkennt man an fremd_id „gmail:eingang:…“ oder „gmail:gesendet:…“.
ALTER TABLE post_mails ADD COLUMN nachricht_id text NOT NULL DEFAULT '' CHECK (char_length(nachricht_id) <= 400);
