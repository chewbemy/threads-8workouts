# Bot Threads – 8workouts

Stesso motore del bot di ChiaraBoutiqueArte, con voce, temi ed emoji di 8workouts.

- **Temi**: tecnica di striking, fight IQ e sparring, condizionamento, forza, allenamento ovunque, recupero e mobilità, disciplina.
- **Formati**: drill, errore comune, cue del coach, mito e verità, allenamento veloce, storia dalla palestra, domanda aperta.
- **Voce**: coach di sport da combattimento, diretto e pratico, in inglese semplice.
- **Emoji**: da 1 a 3 per post, solo 🥊 🔥 ⚡ 💪.
- **Un post su due** va in una community (MMA Threads, Boxing Threads, Fitness Threads).
- **Un post su tre** riceve un primo commento con il link alla guida gratuita: https://8workouts.com/free
- **Avvio graduale**: 5, 8, 11, 14, 17, 20 post nei primi sei giorni, poi 24 al giorno; link nei commenti dal terzo giorno.
- **Post fantasma**: una domanda sull'allenamento ogni 24 ore.

## Messa in funzione

1. **Repository privato** `threads-8workouts` su GitHub con tutti i file di questa cartella (cartelle `.github` e `state` comprese).
2. **Token Threads dell'account 8workouts**: nella stessa app Meta usata per Chiara, *Ruoli dell'app* → aggiungi l'account Threads di 8workouts come **Tester di Threads**, accetta l'invito dall'app Threads (Impostazioni → Account → Autorizzazioni dei siti web → Inviti), poi genera il token utente per quell'account. Se dura 1 ora, convertilo in uno da 60 giorni:
   ```
   curl -G "https://graph.threads.net/access_token" -d grant_type=th_exchange_token -d client_secret=APP_SECRET -d access_token=TOKEN_BREVE
   ```
3. **Secrets** (Settings → Secrets and variables → Actions): `ANTHROPIC_API_KEY`, `THREADS_ACCESS_TOKEN` (quello di 8workouts, NON quello di Chiara), `GH_PAT` (token fine-grained limitato a questo repository, permesso Secrets: Read and write).
4. **Prova**: Actions → Threads post → Run workflow con **dry_run** spuntato. Nel log vedi il post senza pubblicare.
5. **cron-job.org**: nuovo job come quello di Chiara, ma sull'URL
   `https://api.github.com/repos/chewbemy/threads-8workouts/actions/workflows/post.yml/dispatches`
   ogni 30 minuti dalle 13:00 alle 00:30 (Europe/Madrid).

## Da verificare

I nomi delle community devono coincidere con quelli che vedi su Threads. `MMA Threads` esiste; controlla `Boxing Threads` e `Fitness Threads` in `config.json` → `communities` (se una non esiste metti `"active": false`). `Gym Threads` è pronta ma spenta.

## Modifiche frequenti (`config.json`)

- `link_every`: ogni quanti post c'è il commento con link (3).
- `products`: il link usato nei commenti. L'abbonamento è già pronto ma spento (`"active": false`); accendilo per alternare guida gratuita e abbonamento.
- `pillars`, `formats`, `voice`, `rules`: cosa e come scrive.
- `emoji.palette`: emoji ammesse.
- `max_posts_per_24h` e `ramp`: ritmo di pubblicazione.
