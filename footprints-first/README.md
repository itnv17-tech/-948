# 발자국이 먼저 왔다 / The Footprints Came First

6분짜리 오리지널 단편 SF 미스터리의 전체 소스입니다. 영어 내레이션, 한국어 자막. 영상, 음악, 효과음 배치, 편집까지 모두 코드로 만듭니다.
완성된 영상과 외부 자료(인체 메시, 음성 모델, 악기 표본, 글꼴)는 저장소에 들어 있지 않습니다.

- `v2/` 현재 판. Blender Cycles로 렌더링합니다.
- 바로 아래의 `.py` 파일들은 직접 짠 소프트웨어 렌더러로 만든 첫 판입니다.

## v2의 구조

| 단계 | 파일 |
| --- | --- |
| 각본, 편집표 | `script.py`, `cut.py` |
| 세트, 인물, 그것 | `kit.py`, `world.py`, `room.py`, `mh.py`, `people.py`, `act.py`, `thing.py`, `textures.py`, `tile.py` |
| 장면 연출 | `shots1.py` ~ `shots4.py`, 실행은 `shots.py` |
| 합성과 색 | `comp.py`, `look.py`, `post.py` |
| 소리 | `voice.py`, `snd.py`, `foley.py`, `score.py`, `mix.py` |
| 편집과 출력 | `edit.py`, `extras.py` |

`t_*.py`는 시험용 스크립트입니다. 그중 `t_coplanar.py`는 겹친 면(렌더에서 까만 얼룩이 됨)을 자동으로 찾습니다.

## 만드는 순서

작업 폴더는 환경 변수 `SP`로 정합니다. Python 3.13과 `bpy 5.1`, `numpy`, `opencv-python`, `numba`, `soundfile`, `kokoro-onnx`, `ffmpeg`가 필요합니다.

```sh
python tile.py                      # 나뭇결 무늬 굽기 (처음 한 번)
python shots.py S18 test 1.2 4      # 한 장면을 작게 시험
python shots.py S18                 # 본 렌더링: 키프레임의 색과 깊이 (이미 그린 프레임은 건너뜀)
python patch.py S18 700,300,1100,600 # 그린 뒤에 한 부분만 고쳤을 때, 그 구역만 다시 그려 붙임
python edit.py seg S18              # 24fps로 합성
python voice.py; python foley.py; python score.py; python mix.py
python edit.py final out.mp4 $SP/a2/mix.wav
python extras.py srt out; python extras.py thumb out S18 6 450
```

천천히 움직이는 카메라는 몇 프레임마다 한 장만 렌더링하고, 사이 프레임은 깊이를 이용해 새 시점으로 옮겨 채웁니다. 사람이나 그것이 움직이는 장면은 2~4프레임마다 렌더링하고 사이를 움직임 추정으로 잇습니다. 손이나 빛이 빨리 지나가는 구간(`shots.py`의 `MORE`)은 모든 프레임을 직접 그립니다.

## 쓰인 자료

- 3D 렌더링: Blender Cycles
- 인체 기본형, 옷: MakeHuman / MPFB (CC0)
- 내레이션: Kokoro-82M (Apache-2.0)
- 악기 표본: VSCO 2 Community Edition (Versilian Studios), 업라이트 피아노 (Ivy Audio)
- 현장음: FSD50K 가운데 CC0 녹음
- 글꼴: 고운바탕, Gothic A1, Reenie Beanie, Oswald
