# Levar as emendas e a cena livre para o Studio do Mac

Pedido do Julio em 22/12/2026. Este roteiro é para o Claude que roda no Mac, na pasta do Studio.
O Studio do Mac já tem a linguagem de cinema, as 8 expressões e o easing. **Não faça merge nem pull deste ramo por cima dele**:
as peças 995, 996, 999 e o kit têm outra versão lá, e a do Mac é a que vale.

## O que entra (novidade para o Mac)

| Arquivo deste ramo | O que fazer no Mac |
|---|---|
| `src/faixa_oculta_studio/desenho/pecas/personagens9991.py` | Copiar. Traz `fos_emenda`, `fos_cine`, `fos_no_plano`, `fos_estilhaco`, `fos_penumbra`, `fos_voa` |
| `src/faixa_oculta_studio/desenho/cinema.py` | Comparar com a conferência do Mac e somar só o que faltar: par de emenda (quem sai para um lado entra pelo mesmo lado na cena seguinte) |
| Seção "Linguagem de cinema" de `REGRAS_CENAS` em `desenho/cenas.py` | Somar só o trecho de emendas e de `fos_cine` |
| `CREDITOS.md` | Copiar |
| Função `fos_reage` da `personagens995.py` | Só este conserto: o estado inicial dos dois rostos usa `fromTo` no segundo 0, para o rosto de depois não aparecer no primeiro quadro |

## O que NÃO entra

- `personagens993.py`: é uma ponte só para o kit da nuvem; no Mac valem os cenários e objetos da 996 de lá.
- `personagens995.py`, `personagens999.py`, `personagens9990.py` inteiras. No Mac a 9990 vem de `pecas/movimento.py`; duas cópias rodariam o easing em dobro.
- A remoção da `personagens996.py`: a apagada aqui era outra peça, com o mesmo nome. **A 996 do Mac fica.**
- `kit_proprio/`, `moldes.py`, `vida.py`, `videos/`.

## Passo a passo

1. `git fetch origin claude/cool-sagan-mpqh04`. Ler os arquivos com `git show FETCH_HEAD:<caminho>`, sem trocar de ramo.
2. Fazer uma cópia de segurança da pasta do Studio, com a data no nome. Não apagar nada sem perguntar ao Julio.
3. Confirmar que o Mac tem os nomes de que a 9991 depende: `fos_camera`, `fos_vida`, `fos_deforma`, `_fos_perspectiva`, `_fos_sombra_chao`,
   `_m_ator`, `_fos_json`, `FOS_PLANOS`, `FOS_CAMERAS`, `FOS_CAMADAS`. Se faltar algum ou ele funcionar de outro jeito, adaptar a 9991, não o Mac.
4. Ver como o Mac carrega as peças e garantir que a 9991 venha depois da 995 e da 9990, uma vez só.
5. Aplicar a tabela "O que entra".
6. Rodar todos os testes do Mac. Desenhar duas cenas de teste seguidas, com `sai="esquerda"` e `entra="esquerda"`, e olhar os quadros do corte.
7. Conferir que um vídeo já aprovado continua desenhando igual.
8. Mostrar o teste ao Julio. Se algo falhar, voltar a cópia de segurança e contar o que houve.

Regras do Julio: título, cor, layout, personagem e ritmo não mudam; nada pago; nada de brew; não trocar a engine.
Depois de instalado, fechar o Claude com Cmd+Q e abrir de novo, para o Studio carregar a versão nova.
