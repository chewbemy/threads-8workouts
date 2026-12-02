# Live Rumble / YouTube – timer dei round 8workouts

`python live/make_timer.py timer.mp4 12` crea un video di 48 minuti (12 round: 3:00 lavoro + 1:00 pausa, campana e battito negli ultimi 10 secondi, link alla guida gratuita in sovrimpressione). Zero crediti AI.

## Test gratis (2–3 ore, dal Mac)
1. OBS Studio (gratis) → Sorgenti → **Sorgente multimediale** → scegli `timer.mp4`, spunta **Ripeti**.
2. Impostazioni → Trasmissione → Servizio **Personalizzato**: server e chiave dalla pagina "Go Live" di Rumble.
3. Uscita: 1280x720, 30 fps, 2500 kbps, intervallo fotogrammi chiave 2 s.
4. Avvia la trasmissione e lascia il Mac acceso e collegato alla corrente.

## 24/7 (dopo il test)
Su un server Linux (Oracle Cloud Always Free = 0 €, oppure una VPS da circa 4–5 €/mese):
```
ffmpeg -re -stream_loop -1 -i timer.mp4 -c copy -f flv "rtmp://SERVER_RUMBLE/CHIAVE"
```
Il video viene solo ricopiato (niente ricodifica), quindi basta il server più piccolo.
Non usare GitHub Actions per la diretta: i termini di GitHub non lo permettono e rischieresti l'account con tutti i bot.
