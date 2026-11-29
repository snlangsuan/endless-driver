# Credits and removed settings text

Text taken out of the settings dialog (`#cfg`) on 2026-11-21, kept here to put back later.

## Shortcut line

Removed from the settings dialog of both `engine/endless.html` and `engine/ruin.html`:

```html
<p class="skK">M ปิด/เปิดเสียง · เสียงเพลงปรับที่กล่องเพลง · H ซ่อน/แสดงข้อความ · G เต็มจอ</p>
```

## 3D model credits

Removed from the settings dialog of `engine/endless.html`. The four models are used under CC BY 4.0, which requires credit wherever the game is shared, so this credit must be shown again before the game is published:

- "125cc Scooter - Motorcycle" by T.Arun: https://sketchfab.com/3d-models/125cc-scooter---motorcycle-c3d7935e9adb4191bba3de5ac47f786f
- "Mini bicycle" by Absolute Pen: https://sketchfab.com/3d-models/mini-bicycle-056e8466659f4df5888d4b92d6891e67
- "Carry Pickup | Suzuki | Game ready" by by__Rx: https://sketchfab.com/3d-models/carry-pickup-suzuki-game-ready-e1654a399b9d448a9a7ce200410ac91d
- "Ford Ranger Next-Gen 2023 Sport" by Asadawut.Kaewma: https://sketchfab.com/3d-models/ford-ranger-next-gen-2023-sport-e93ac097ee9a46a4a9decca9aceed03c
- "2016 Mazda MX-5 Miata" by Galaxy Car Showroom: https://sketchfab.com/3d-models/2016-mazda-mx-5-miata-922ff6fec90340ed8cf5aabe38dd1ad2 (the player's car, `engine/assets/mx5.bin`, made by `scripts/mx5.py`: mirrored to right-hand drive, the maker's emblem left out, the other badges kept, the lamps' lenses left out so that their insides are seen; added 2026-11-24, not yet in the dialog paragraph below)
- "GR86 2021" by Galaxy Car Showroom: https://sketchfab.com/3d-models/gr86-2021-0d83090a0d484d98b6749dbbf9b4a111 (the player's second car, `engine/assets/gr86.bin`, made by `scripts/gr86.py`: mirrored to right-hand drive, the maker's emblem, cabin and engine left out, its own name badges kept, repainted red; added 2026-11-25, not yet in the dialog paragraph below)
- "Anime Character Base mesh" by Marc Ed: https://sketchfab.com/3d-models/anime-character-base-mesh-1ab99094be564a86a0dd21e23cebc5de (the people of the towns, `engine/assets/people.bin`, made by `scripts/people.mjs`: the figure made fewer in faces and into a man and a woman, its arms brought down, clothes and hair made round it), CC BY 4.0
- "Male Rover1_02 wuthering waves" by ilyakardailskiy: https://sketchfab.com/3d-models/male-rover1-02-wuthering-waves-9990a963a5da4cceaee55d062a8d5439 (the MX-5's driver, `engine/assets/driver.bin`, made by `scripts/driver_pose.py` and `scripts/driver.py`: given a skeleton and seated at the wheel, its two long plaits and the spare face overlays left out, cut to what is inside the cabin; added 2026-11-29, not yet in the dialog paragraph below), CC BY 4.0
- License: CC BY 4.0, https://creativecommons.org/licenses/by/4.0/
- Changes made: the models were simplified and split into paintable parts for the game.

The paragraph as it stood in the dialog:

```html
<p class="skK">โมเดลมอเตอร์ไซค์: <a href="https://sketchfab.com/3d-models/125cc-scooter---motorcycle-c3d7935e9adb4191bba3de5ac47f786f" target="_blank" rel="noopener" style="color:inherit">“125cc Scooter - Motorcycle”</a> โดย T.Arun และโมเดลจักรยาน: <a href="https://sketchfab.com/3d-models/mini-bicycle-056e8466659f4df5888d4b92d6891e67" target="_blank" rel="noopener" style="color:inherit">“Mini bicycle”</a> โดย Absolute Pen และโมเดลรถกระบะ: <a href="https://sketchfab.com/3d-models/carry-pickup-suzuki-game-ready-e1654a399b9d448a9a7ce200410ac91d" target="_blank" rel="noopener" style="color:inherit">“Carry Pickup | Suzuki | Game ready”</a> โดย by__Rx และ <a href="https://sketchfab.com/3d-models/ford-ranger-next-gen-2023-sport-e93ac097ee9a46a4a9decca9aceed03c" target="_blank" rel="noopener" style="color:inherit">“Ford Ranger Next-Gen 2023 Sport”</a> โดย Asadawut.Kaewma (ทั้งหมดใช้สัญญาอนุญาต <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener" style="color:inherit">CC BY 4.0</a>) ย่อรายละเอียดและแยกส่วนสีสำหรับเกมนี้</p>
```
