# ODE Solver

Birinci mertebe diferansiyel denklemleri adım adım çözen, sonucu denklemde
yerine koyarak kontrol eden ve çözüm eğrilerini çizen bir Python programı.
Diferansiyel Denklemler dersi için geliştirildi.

![Eğim alanı ve çözüm eğrileri](docs/ornek-grafikler.jpg)

## Çözdüğü denklem türleri

| Tür | Biçim | Yöntem |
|---|---|---|
| Ayrılabilir | `y' = f(x) g(y)` | Değişkenleri ayırıp iki tarafın integralini alma |
| Homojen | `f(λx, λy) = f(x, y)` | `y = ux` dönüşümü |
| Lineer | `y' + P(x) y = Q(x)` | `μ = e^(∫P dx)` |
| Exact | `M dx + N dy = 0`, `My = Nx` | `u = ∫M dx + h(y)` |
| İntegrasyon çarpanı | `M dx + N dy = 0`, `My ≠ Nx` | `μ(x)`, `μ(y)`, `μ(xy)`, `μ(x±y)`, `μ(x²±y²)` |

## Kurulum

Python 3.10 veya üstü gerekir.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Pencere açılmıyorsa Tkinter eksiktir. Ubuntu'da `sudo apt install python3-tk`
ile kurulur.

## Kullanım

```bash
ode-solver                       # pencereyi aç
ode-solver --cli                 # terminalde çalış
ode-solver --plot grafik.png     # terminalde çöz, grafiği kaydet
```

Denklemi alıştığın gibi yazabilirsin:

```text
y' = (x^2+y^2)/(2xy)
dy/dx = -y*cosx
y' + 3y/x = x^3
(x^2+y^2)dx - 2xy dy = 0
```

`sinx^2` veya `1/2x` gibi iki anlama gelebilen yazımlarda program tahmin
yürütmez, nasıl yazman gerektiğini söyler.

Python içinden:

```python
from ode_solver import Method, parse_equation, solve

solution = solve(parse_equation("y' = e^y sinx"), Method.SEPARABLE)
print(solution.implicit)  # Eq(-exp(-y), C - cos(x))
print(solution.explicit)  # [Eq(y, -log(C + cos(x)))]
```

## Proje yapısı

```text
src/ode_solver/
├── parsing/        yazılan metni denkleme çevirir, belirsiz yazımları yakalar
├── solvers/        her yöntem için bir modül ve ortak solve() fonksiyonu
├── integration/    integral alma, doğrulama ve yöntemi açıklama
├── gui/            Tkinter penceresi ve tuş takımı
├── plotting.py     eğim alanı ve çözüm eğrileri
└── cli.py          terminal arayüzü
tests/              sınav tipi 215 soru, girdi okuyucu ve arayüz testleri
```

Bir denklemin izlediği yol: metin → `parse_equation` → `FirstOrderODE(M, N)` →
`solve` → `Solution` (adımlar, genel çözüm, açık çözüm).

## Testler

```bash
pip install -e ".[dev]"
pytest -n auto
```

Çözücü testleri cevabı ezberden karşılaştırmaz: bulunan her çözümün türevi
alınır ve denklemi sağlayıp sağlamadığına bakılır.

## Sınırlar

- Değişkenler `x` ve `y` olmalı. Başlangıç koşulu desteklenmiyor.
- `x` pozitif kabul edilir, grafikler `0 < x ≤ 5` aralığında çizilir.
- Tek bir integral için en fazla 25 saniye denenir. Zaman sınırı Windows'ta çalışmaz.

## İsteğe bağlı: Claude yedeği

SymPy'nin alamadığı integraller Claude'a sorulabilir. Gelen sonuç, türevi alınıp
doğrulanmadan kullanılmaz. Açmak için `pip install -e ".[ai]"` ile paketi kur ve
`ANTHROPIC_API_KEY` ortam değişkenini tanımla. Bu bölüm sahte cevaplarla test
edildi, gerçek API ile henüz denenmedi. Program anahtarsız da çalışır.
