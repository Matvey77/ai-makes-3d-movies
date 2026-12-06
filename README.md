<div align="center">

# ИИ снимает 3D-мультики

**Не видеогенерация «чёрным ящиком», а настоящая 3D-студия из кода:**<br />
ИИ-агенты **Codex** и **Antigravity** сами собрали 460 объектов, 16-костный скелет, 36-метровый ТЦ, 6 камер, свет, 27 текстур 2K, музыку и 720-кадровый 1080p-мультфильм в **Blender 5.3**, **Three.js** и **HyperFrames**.

<p>
  <a href="https://matvey77.github.io/ai-makes-3d-movies/"><img src="https://img.shields.io/badge/Открыть_витрину-Видео_со_звуком_+_3D_в_браузере-2d93ff?style=for-the-badge" alt="Открыть интерактивную витрину" /></a>
  <a href="https://github.com/Matvey77/ai-makes-3d-movies/releases/tag/v1.0"><img src="https://img.shields.io/badge/Release_v1.0-Скачать_1080p_MP4-1e293b?style=for-the-badge" alt="Скачать мастер-видео 1080p" /></a>
</p>

<br />

<a href="https://matvey77.github.io/ai-makes-3d-movies/#cinema" title="Открыть полную версию со звуком в 1080p">
  <img src="./assets/media/hero-split-preview.webp" alt="Сравнение Three.js (слева) и Blender 5.3 EEVEE Raytracing (справа) — нажмите, чтобы смотреть со звуком" width="900" />
</a>

<p>
  <strong><a href="https://matvey77.github.io/ai-makes-3d-movies/">▶ Смотреть все 4 версии ролика со звуком, тянуть шторку «Было ↔ Стало» и крутить 3D в браузере</a></strong>
</p>

</div>

---

## С чего всё началось: 1 реальное фото → 3D-мультфильм

Весь проект вырос из **одного обычного фото из торгового центра**. ИИ-агенты сами разобрали снимок и перенесли в код кота в наушниках, колпаки-диафрагмы, мальчика, киоск с футболкой, зелёную стену и даже вывеску `COACH` — а затем превратили это фото в живой 3D-вьюер и 24-секундный мультфильм в Blender 5.3:

<div align="center">
  <img src="./assets/media/origin-to-movie.png" alt="Эволюция от одного реального фото из ТЦ через CAD и Three.js к 3D-мультфильму в Blender 5.3" width="900" />
</div>

---

## За ширмой: как ИИ-агенты делают 3D-кино из кода

Вместо того чтобы просить видео-нейросеть «нарисуй мультик» и молиться, чтобы персонаж не расплылся через 3 секунды, агенты написали Python-скрипты (`bpy` / `bmesh`) и построили **полноценную редактируемую 3D-сцену в Blender 5.3** — с настоящей топологией, костями, светом, камерами и трассировкой отражений.

<div align="center">
  <img src="./assets/media/bts-vfx-wipe.webp" alt="VFX-разбор кадра: Сетка → Скелет и свет → Чистый Blender 5.3 EEVEE → Финал с HyperFrames" width="900" />
  <br />
  <sub>Один и тот же кадр (415 из 720): полигональная сетка → 16-костный скелет <code>Mom_Rig</code> и студийный свет → чистый рендер Blender 5.3 EEVEE Raytracing → финальный гибрид с комикс-плашками HyperFrames.</sub>
</div>

<br />

### Съёмочная площадка 36 м (потолок снят)

Агент построил настоящий павильон торгового центра с двумя бутиками `COACH`, колоннами, киосками, мокрой лужей, расставил 6 камер (оранжевые пирамиды), студийные софтбоксы (жёлтые рамки) и проложил траекторию кота-машинки на все 720 кадров (голубая линия):

<div align="center">
  <img src="./assets/media/bts-mall-godview.png" alt="Общий вид сверху на 36-метровый павильон ТЦ в Blender 5.3 с камерами, светом и траекторией кота" width="900" />
</div>

<br />

### Скелет, топология и 27 процедурных 2K-текстур

Слева — настоящий скелет мамы (`Mom_Rig`, 16 костей Armature) в позе комедийного падения. Справа — кот-машинка (129 деталей, `SubSurf` + глянцевый Clearcoat + LED-наушники). Все 27 текстур (глаза, эмоции, вывеска `COACH`, кириллический знак «Осторожно! Мокрый пол!») сгенерированы Python-скриптом и упакованы прямо внутрь `.blend`:

<div align="center">
  <img src="./assets/media/bts-rig-character.png" alt="Скелет мамы Mom_Rig (16 костей) и топология кота-машинки (129 деталей)" width="900" />
</div>

<details>
  <summary><strong>Показать атлас 2K-текстур и 4-слойную раскладку кадра</strong></summary>
  <br />
  <img src="./assets/media/bts-textures-atlas.png" alt="Атлас 12 из 27 процедурных 2K-текстур" width="900" />
  <br /><br />
  <img src="./assets/media/bts-4pass-strip.png" alt="4 слоя одного кадра: сетка, риг/свет, чистый EEVEE, финал HyperFrames" width="900" />
</details>

> **Пощупать сцену самому:** скачайте [cat_chase_blender.blend](./projects/cat-chase-blender/cat_chase_blender.blend) (`2.6 МБ`, все 27 текстур внутри), откройте в **Blender 5.3** и нажмите **Пробел** — вся 24-секундная анимация пойдёт в реальном времени. Исходные 9 модульных скриптов лежат в [projects/cat-chase-blender/scripts](./projects/cat-chase-blender/scripts).

---

## Как мы к этому пришли: 4 шага эволюции

| Этап | Инструменты | Что собрали | Главный вывод |
| :--- | :--- | :--- | :--- |
| **1. Инженерный CAD** | `Forma` (CAD → `.glb`) | [Русский мост, Владивосток](https://matvey77.github.io/ai-makes-3d-movies/demos/russky-bridge/viewer.html) по спутниковому рельефу DEM + OSM и первая модель кота из 61 детали | Отлично для инженерки, но нет художественного света, рига и живой анимации → **удалили `Forma` из стека** |
| **2. Интерактивный 3D-веб** | `Three.js r187` | [Живой 3D-вьюер Синего кота](https://matvey77.github.io/ai-makes-3d-movies/demos/blue-cat-threejs/) (`0.11 МБ` чистого JS, LED-наушники, отражения пола, экспорт `.glb`) | Мгновенно открывается на любом телефоне и ПК — крутите мышкой прямо в браузере |
| **3. Первый 3D-мульт в браузере** | `Three.js` + `HyperFrames` + `ACE-Step` | 24-секундный ролик **«Турбо-побег по ТЦ»** (6 планов, комикс-плашки, локально сгенерированная на GPU музыка + 12 SFX) | Весело и быстро, но освещение и материалы выдают браузерный WebGL |
| **4. Студийный 3D-гибрид** | `Blender 5.3` (EEVEE Raytracing + `mcp-for-blender`) + `HyperFrames` | Полный ремейк «Турбо-побега» в **Blender 5.3** на AMD RX 6600 (720 кадров 1080p) + комикс-слой и звук поверх в HyperFrames | Киношный свет, отражения `Planar LightProbe`, AgX Bloom и живая `.blend`-сцена |

<div align="center">
  <img src="./assets/media/compare-contact-sheet.png" alt="Синхронное сравнение 4 ключевых планов: Three.js слева, Blender 5.3 справа" width="900" />
</div>

---

## Попробовать прямо сейчас

- **Смотреть все 4 ролика со звуком + тянуть шторку «Было ↔ Стало»:** [matvey77.github.io/ai-makes-3d-movies](https://matvey77.github.io/ai-makes-3d-movies/)
- **Покрутить 3D-кота мышкой в браузере:** [demos/blue-cat-threejs](https://matvey77.github.io/ai-makes-3d-movies/demos/blue-cat-threejs/)
- **Покрутить 3D-модель Русского моста (3.2 × 3.2 км):** [demos/russky-bridge](https://matvey77.github.io/ai-makes-3d-movies/demos/russky-bridge/viewer.html)
- **Открыть живой проект в Blender 5.3:** [projects/cat-chase-blender/cat_chase_blender.blend](./projects/cat-chase-blender/cat_chase_blender.blend)
- **Скачать оригинальные Full HD MP4 без веб-сжатия:** [GitHub Release v1.0](https://github.com/Matvey77/ai-makes-3d-movies/releases/tag/v1.0)
