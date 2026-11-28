# VI · Mac devlog

Diario técnico del port nativo a Apple Silicon. Sitio estático: `posts/*.md` → `build.py` → `docs/`
(GitHub Pages sirve `docs/`). Publicado en https://estebanpdns.github.io/mac-port-devlog/

## Añadir una entrada (un comando)

```sh
python3 -I blog/new_post.py --title "Título" --summary "Una línea." --tags a,b \
  --image /ruta/abs/captura1.png --image /ruta/abs/captura2.png \
  --body-file /tmp/cuerpo.md --publish
```

- En el cuerpo, las imágenes son `![pie de foto]({img1})`, `{img2}`… (se reducen a 1600 px JPEG).
- Métricas en baldosas:
  ```metrics
  FPS | 30 | menús, 320 s
  RAM | 2,5 GB | pico
  ```
- `--publish` reconstruye y sube a GitHub (cuenta EstebanPdNS) con `publish.sh`.
- Solo números que estén en los logs/capturas. Nunca inventados.

Ver en local: `python3 -m http.server 8642 --bind 127.0.0.1 --directory blog/docs`.
