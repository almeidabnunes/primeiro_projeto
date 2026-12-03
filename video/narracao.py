# Gera a narração (voz Piper pt-BR, offline), ajusta a duração de cada tela à fala
# e monta a faixa de áudio final (voz + trilha).
# Uso: python3 narracao.py <modelo.onnx> <pasta_saida>
# Voz: https://github.com/rhasspy/piper/releases/download/v0.0.2/voice-pt-br-edresson-low.tar.gz (pip install piper-tts)
import json, re, subprocess, sys, wave, os
import numpy as np

MODEL, OUT = sys.argv[1], sys.argv[2]
HTML = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'escalas.html')
SR = 44100
LEAD, TAIL = 0.6, 1.0   # respiro antes/depois da fala em cada tela

FALAS = [
 'Olá! A N três Contabilidade preparou este guia rápido sobre as novas regras das escalas de trabalho, que valem a partir de dezesseis de dezembro.',
 'A jornada semanal vai diminuir em duas etapas. Primeiro, para quarenta e duas horas por semana, durante um ano. A partir de dezesseis de dezembro de dois mil e vinte e sete, para quarenta horas. O limite de oito horas por dia continua.',
 'Cada empregado passa a ter duas folgas por semana, de vinte e quatro horas seguidas cada. Uma delas, de preferência, no domingo. Podem ser em dias seguidos ou separados, dentro da mesma semana.',
 'Se a empresa trabalha de segunda a sábado, pode continuar abrindo aos sábados, mas a escala de cada empregado muda. Respeite as oito horas por dia, o limite semanal, as duas folgas, e os intervalos.',
 'Na transição, é possível distribuir as quarenta e duas horas em cinco dias, com até oito horas e vinte e quatro minutos por dia, sem adicional de hora extra nesses vinte e quatro minutos. Isso vale se não houver acordo ou convenção coletiva, e só até dezembro de dois mil e vinte e sete. A regra vem de uma liminar do Supremo, que ainda será julgada pelo Plenário.',
 'Se a empresa funciona todos os dias, pode manter, organizando equipes em revezamento. Cada empregado precisa ter as duas folgas. Folga semanal não é o mesmo que o descanso entre jornadas. Quem trabalha aos domingos precisa de escala de revezamento mensal.',
 'E a folga no domingo? No comércio, pelo menos uma vez a cada três semanas. Nas demais atividades, de preferência uma vez a cada quatro. Para mulheres que trabalham aos domingos, a folga dominical deve ser quinzenal.',
 'Atenção a uma exceção: com convenção ou acordo coletivo, a portaria do Ministério do Trabalho permite compensar folgas, com média de duas por semana no mês, e pelo menos uma a cada seis dias de trabalho. Confira sempre a norma da sua categoria.',
 'Na escala doze por trinta e seis, vale a média do mês. Divida as horas trabalhadas pelos dias do mês, e multiplique por sete.',
 'Exemplo: mês de trinta dias, quinze plantões, cento e oitenta horas. Na fase de quarenta e duas horas, está no limite. Na fase de quarenta horas, passa oito horas e trinta e quatro minutos, que devem ser compensadas ou pagas como extras, conforme a convenção.',
 'O que fazer agora? Identifique o regime de cada empregado, levante as horas trabalhadas, veja quem trabalha nos fins de semana e feriados, defina as duas folgas, atualize as escalas, e envie tudo ao escritório antes de implantar.',
 'Estas orientações seguem a Emenda Constitucional cento e quarenta e um, o decreto e a portaria do Ministério do Trabalho, a CLT, e a decisão do Supremo.',
 'Antes de mudar a escala, fale com a gente. A N três Contabilidade está à disposição.',
]

def tts(text, path):
    subprocess.run([sys.executable, '-m', 'piper', '-m', MODEL, '-f', path, '--length-scale', '0.74',
                    '--sentence-silence', '0.25'], input=text.encode(), check=True, capture_output=True)
    raw = os.path.join(OUT, 'tmp.wav')
    # reamostra para 44,1 kHz e suaviza agudos
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-ar', str(SR), '-ac', '1',
                    '-af', 'highpass=f=70,lowpass=f=7600', raw], check=True)
    w = wave.open(raw); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return a

os.makedirs(OUT, exist_ok=True)
clips = [tts(t, os.path.join(OUT, f'f{i:02d}.wav')) for i, t in enumerate(FALAS)]

# ajusta durações das telas no HTML e escala os atrasos das animações
html = open(HTML, encoding='utf-8').read()
parts = re.split(r'(<section class="scene[^"]*"[^>]*>)', html)
durs = []; k = 0
for j in range(1, len(parts), 2):
    old = float(re.search(r'data-dur="([\d.]+)"', parts[j]).group(1))
    orig = float(re.search(r'data-orig="([\d.]+)"', parts[j]).group(1)) if 'data-orig' in parts[j] else old
    new = round(max(orig, LEAD + len(clips[k]) / SR + TAIL), 2)
    f = (new - TAIL) / (orig - min(TAIL, orig / 4))
    parts[j] = re.sub(r'data-dur="[\d.]+"', f'data-dur="{new}"', parts[j])
    if 'data-orig' not in parts[j]:
        parts[j] = parts[j].replace('data-dur=', f'data-orig="{orig}" data-dur=')
    # atrasos: guarda o original em data-d0 e espalha ao longo da fala (no máx. 70% da tela)
    body = parts[j + 1].split('</section>', 1)
    def rep(m):
        d0 = float(m.group(1) or m.group(2))
        return f'data-d0="{d0}" data-d="{round(min(d0 * max(f, 1), (new - TAIL) * 0.7), 2)}"'
    body[0] = re.sub(r'(?:data-d0="([\d.]+)" )?data-d="([\d.]+)"', rep, body[0])
    parts[j + 1] = '</section>'.join(body)
    durs.append(new); k += 1
open(HTML, 'w', encoding='utf-8').write(''.join(parts))

total = sum(durs)
voz = np.zeros(int(SR * (total + 0.5)), np.float32); t = 0.0
for d, c in zip(durs, clips):
    s = int((t + LEAD) * SR); voz[s:s + len(c)] += c; t += d
voz = voz / np.abs(voz).max() * 0.9
w = wave.open(os.path.join(OUT, 'voz.wav'), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((voz * 32767).astype(np.int16).tobytes()); w.close()
json.dump({'durs': durs, 'total': total}, open(os.path.join(OUT, 'tempos.json'), 'w'))
print('total', round(total, 1), 'durs', durs)
