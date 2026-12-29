"""《발자국이 먼저 왔다》 v2 각본.

원칙
1. 폭탄을 먼저 보여준다: 첫 장면에서 문 앞에 나란히 찍힌 발자국 한 쌍. 무언가는 반드시 거기 서게 된다.
2. 시계를 놓는다: 발자국은 5분에 하나씩, 숲 쪽부터 사라진다. 36개 x 5분 = 180분. 자정.
3. 보여주지 않는다: 나무인 줄 알았던 것 -> 발 -> 그림자 -> 손 -> 문틈. 전신은 문이 열릴 때까지 없다.
4. 사람은 겁이 나면 바로 도망치지 않는다: 확인하고, 재고, 부정하고, 안 보려 하고, 끝내 기다림을 못 견뎌 문을 연다.
5. 무서웠던 단서(발자국, 거꾸로 된 목소리, 검은 그림, 뒷모습)는 마지막에 전부 다른 뜻으로 읽힌다.

(id, 영어 내레이션, 한국어 자막)"""
LINES = [
 # 1막: 발견
 ("a1", "Someone had been standing at my door.", "누군가 내 문 앞에 서 있었다."),
 ("a2", "Facing it. For a long time, to judge by the depth.", "문을 마주 보고. 깊이로 보아, 아주 오랫동안."),
 ("a3", "Then they had turned around, and walked away into the trees.", "그러고는 돌아서서, 숲으로 걸어 들어갔다."),
 ("a4", "There were no footprints coming in.", "들어온 발자국은, 없었다."),
 ("b1", "I checked the rooms. There are two.", "방을 확인했다. 방은 두 개뿐이다."),
 ("b2", "I keep the weather station at Cloud Pass. In winter, the road is closed.", "나는 구름재 기상관측소를 지킨다. 겨울이면 길이 끊긴다."),
 ("b3", "There is no one up here to leave footprints.", "이 위에는, 발자국을 남길 사람이 없다."),
 ("b4", "When I am frightened, I measure things.", "나는 겁이 나면, 잰다."),
 ("b5", "Fifty-four centimetres. Five toes. No shoe.", "54센티미터. 발가락 다섯. 맨발."),
 ("c1", "I put a flag beside every one. Forty, from my door to the trees.", "하나하나 옆에 깃발을 꽂았다. 문에서 숲까지, 마흔 개."),
 ("c2", "I did not go in.", "안으로는 들어가지 않았다."),
 # 2막: 규칙
 ("d1", "That evening, there was a voice on the emergency channel.", "그날 저녁, 비상 채널에 목소리가 있었다."),
 ("d2", "I recorded it. It was not a language.", "녹음했다. 사람의 말이 아니었다."),
 ("d3", "At nine o'clock, the last four flags had nothing beside them.", "아홉 시. 맨 끝 깃발 네 개 옆에, 아무것도 없었다."),
 ("d4", "It had not snowed.", "눈은 오지 않았다."),
 ("d5", "I looked down to write the time.", "시간을 적으려고 고개를 숙였다."),
 ("d6", "When I looked up, there was one less.", "고개를 들자, 하나가 줄어 있었다."),
 ("d6b", "And the tree beside it was gone.", "그 옆에 서 있던 나무도 없었다."),
 ("d6c", "There are no trees on that field.", "그 들판에는, 나무가 없다."),
 ("d7", "They were not being covered. They were being taken back.", "덮이는 게 아니었다. 거두어지고 있었다."),
 ("d8", "One every five minutes. From the forest, toward my door.", "5분에 하나씩. 숲에서부터, 내 문을 향해."),
 ("d9", "I did the sum. Midnight.", "계산해 보았다. 자정이었다."),
 # 확인
 ("e1", "At eleven, I decided it was only the wind. I went out to prove it.", "열한 시, 나는 바람이라고 믿기로 했다. 확인하러 나갔다."),
 ("e2", "I could have raised the light.", "불빛을 더 올릴 수도 있었다."),
 ("e3", "I didn't.", "올리지 않았다."),
 ("e4", "As long as I didn't look, I could still be wrong.", "보지 않는 동안은, 아직 내가 틀렸을 수도 있으니까."),
 ("e5", "The toes were pointing away from me. It was coming backward.", "발끝이 반대쪽을 향해 있었다. 그것은, 뒷걸음질로 오고 있었다."),
 # 포위
 ("f1", "Five minutes is a long time to listen to nothing.", "5분은, 아무 소리도 없는 걸 듣고 있기엔 긴 시간이다."),
 ("f2", "When I was seven, I was lost in that forest for one night.", "일곱 살 때, 나는 저 숲에서 하룻밤을 잃어버렸다."),
 ("f3", "This is what I drew when they found me.", "사람들이 나를 찾았을 때, 내가 그린 그림이다."),
 ("f4", "I thought, it has come back for me.", "생각했다. 나를 데리러 돌아왔구나."),
 ("f5", "It didn't knock.", "그것은 두드리지 않았다."),
 ("f6", "It stood exactly where the footprints had said it would.", "발자국이 말해 준 바로 그 자리에, 서 있었다."),
 # 3막: 뒤집기
 ("g1", "Everything about it was backward.", "그것은 전부 거꾸로였다."),
 ("g2", "So I turned the tape around.", "그래서 나는, 테이프를 거꾸로 돌렸다."),
 ("tp", "Don't be afraid. It's only me.", "“무서워하지 마. 나야.”"),
 ("g3", "It was my voice.", "내 목소리였다."),
 ("i1", "The footprints came first.", "발자국이 먼저 왔다."),
 ("i2", "The rest of it took me twenty-six years.", "나머지를 만드는 데, 스물여섯 해가 걸렸다."),
 ("i3", "It had a long way to walk. All the way back, to the night I was seven.", "먼 길이었다. 내가 일곱 살이던, 그 밤까지."),
 ("i4", "That night, I saw it from the front.", "그날 밤 나는, 그것을 앞에서 보았다."),
 ("i5", "In the morning, they found one set of footprints. They told me I had been alone.", "아침에 사람들은 발자국을 한 줄만 찾았다. 나더러, 혼자였다고 했다."),
 ("i6", "I told them it was a light.", "그건 빛이었다고, 나는 말했다."),
 ("i7", "All they had given me was a black crayon.", "그 사람들이 준 크레용은, 검은색뿐이었다."),
]
