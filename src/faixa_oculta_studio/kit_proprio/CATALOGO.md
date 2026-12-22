# Catálogo do kit próprio do Studio

Quadro 720x1280, chão em y=905, carimbo em TOP=168, legenda reservada de y=960 a y=1110. Pés do boneco em (x, y).
Todo id serve para animar por "#id". SVG vai em `arte`; textos (cst, big, tag) vão em `textos`; movimento devolve JS.

## Textos
- `cst(id, html, TOP, tam)` carimbo com borda; bate com `slam("#id", at(i, segundo), rot, sid)`
- `big(id, html, top, tam, estilo)` título grande; `OR("X")`/`ORD("X")` palavra em laranja
- `tag(id, "NOME", left, top)` etiqueta com o nome; `txt(x, y, texto, tam, cor)` texto dentro do desenho

## Gente
- `person(pid, x, y, s, body, color, hairk, hairc, brows, mouth, lid, look, nose, cheeks, mustache, closed, arm_l, arm_r, arms_front, flip)`
  - body: shirt, terno, camiseta, moletom · hairk: curto, topete, longo, crespo, coque
  - mouth: flat, grin, o, frown, smile, talk · brows: soft, up, worried, angry, sleepy, none · mustache: "thick" ou "thin"
  - braço = (ângulo, item): 0 para baixo; esquerda sobe com positivo, direita com negativo; item: mic, phone, folha, point
- `moca1`, `rapaz1`, `reporter1` (pid, x, y, s, **kw): gente genérica
- `recol(svg, pele, nariz)`, `with_back(svg, pid, cabelo_atras)`, `calca(cor)`, `BASE` (contorno do tronco)
- `passante(x, y, s, cor, tipo, id)`: gente de perfil, sem rosto (tipo 0, 1 chapéu, 2 bolsa)

## Lugares
- `floor(905, dark)` tábuas; `R(i, cor1, cor2)` raios com `RJ(i, d)`; `raios(id, cx, cy, (c1, c2))`
- `rua(y, noite)`, `parede(cor, y)`, `predio(x, y, w, h, cor, (cols, lins), acesas)`, `casinha(id, x, y, s, cor, acesa)`
- `janeloes(id, x, y, w, h, dentro, escuro, reflexo)` nove janelões de vidro (anima `#id-luz` e `#id-ref`)
- `vitrine(id, x, y, w, h, dentro, letreiro)` loja com toldo e vidro
- `mapa(id, x, y, k, uruguai)` Brasil (e Uruguai); `ponto_mapa(lon, lat, x, y, k)` devolve (x, y) na tela

## Objetos
- `disco(id, x, y, r, l1, l2)`, `capa_lp(id, x, y, s, titulo, cor, rot)`, `cassete(id, x, y, s, rot, rotulo)`, `alto_falante(id, x, y, s)`
- `nota(id, x, y, s, cor, dupla)`, `notas(id, x, y, s)`, `bulb(id, x, y, s)`, `qmark(id, x, y, s)`, `calpage(id, x, y, s, topo, numero, larg, cor)`
- `cadeado`, `papel(id, x, y, s, titulo, rot)`, `celular(id, x, y, s, tela, texto, rot)`, `carro(id, x, y, s, cor, poeira)`
- `camera_tv`, `cartaz(id, x, y, s, l1, l2, rot)`, `aviao` (id, x, y, s); base: `ret`, `circ`, `_p(caminho, fill, sw)`, `g(id, svg, x, y, s, rot)`

## Movimento (d = duração da cena)
- `osc(sel, "y: -8", d, periodo)`, `headbob(pid, d)`, `jump(pid, t, altura)`, `jig(pid, d)`, `balanca(sel, d, graus, periodo)`, `gira(sel, d, graus)`
- `slam(sel, t, rot, sid)`, `pop(sel, t)`, `esc(sel, t)`, `entra(sel, dx, dy, t, dur)`, `some(sel, t, dur)`
- `anda(sel, dx, d, t)`, `passo(sel, d)`, `conta(id, ate, t, dur, sufixo)` contador; `at(i, segundo_do_video)`
