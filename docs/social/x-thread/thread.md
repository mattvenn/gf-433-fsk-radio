# X thread: the FSK radio explainer

One clip per post, each a 5-second loop (1080 × 1350, H.264), made for phones. Copy each post's text from its block.
Post 10 links to the live explainer, so push the latest explainer to the website before posting.
X counts every link as 23 characters, and each post here is under 280.

Re-make the clips with `node docs/social/rec.js all` while the explainer is served on `localhost:8123`
(`cd docs && python3 -m http.server 8123`).

## 1. Intro: `1_intro.mp4`

```
My second radio chip: an FSK transceiver at 433.92 MHz on four Tiny Tapeout tiles, GlobalFoundries 180 nm.

No inductor - a ring of 5 inverters makes the carrier, and the RP2350 keeps it on frequency.

There's an interactive explainer that shows how it works. A thread 👇
```

## 2. FSK: `2_fsk.mp4`

```
FSK is frequency-shift keying: a 1 is sent 100 kHz above 433.92 MHz, a 0 is 100 kHz below.

My first radio chip used on-off keying. Keeping the carrier on means the transmitter runs at full swing all the time, and the receiver doesn't care how strong the signal is.
```

## 3. Mixer: `3_mixer.mp4`

```
The receiver first mixes the signal down to 100 kHz, where filtering and gain are easy.

A mixer is just 4 switches, chopping the signal at the local oscillator's rate. Two mixers fed 72° apart (I and Q): which one leads tells you if it's a 1 or a 0.
```

## 4. Mixing down: `4_mixing.mp4`

```
The two tones at the antenna, and after the mixers at ±100 kHz.

Here the received power drops from −70 to −115 dBm and the tones sink into the receiver's own noise.
```

## 5. I/Q: `5_iq.mp4`

```
Plot I against Q and you get an arrow that turns: anticlockwise for a 1, clockwise for a 0.

Two limiters keep only the signs, so the chip sends just 2 bits to the RP2350, and together they say which quadrant the arrow is in.
```

## 6. Floorplan: `6_floorplan.mp4`

```
Every block twice: where it sits in the functional diagram, then where it really is on the 693 × 325 µm layout.

The digital macro is the biggest block. The ring oscillator that makes the carrier is just 18 × 52 µm.
```

## 7. Fine tuning: `7_mdac.mp4`

```
Tuning: a 5-bit DAC moves the ring about 20 MHz a step, and a 10-bit DAC fills in with steps of about 31 kHz.

For finer still, a sigma-delta modulator adds one extra step on some clocks and not others. The ring averages it out.
```

## 8. Why not plain binary: `8_carry.mp4`

```
Why not a plain binary DAC? No two transistors match: here each unit is off by about 2.9 %.

At the major carry, 511 → 512, about 1 chip in 5 would step backwards. So the top 5 bits are thermometer-coded, and in the model none do.
```

## 9. Decoder: `9_decoder.mp4`

```
The RP2350's PIO watches the 2 bits like a rotary encoder and counts quadrant steps. A clean bit counts about ±8, and its sign is the bit.

The receiver model gets 1 bit error in 1000 at about −110 dBm at 10 kbit/s.
```

## 10. Link (no clip, or reuse `1_intro.mp4`)

```
It's all simulation so far: the chip is going on the Tiny Tapeout GF180MCU shuttle and hasn't been made yet.

Generative AI agents did the design, layout, simulations and explainer from my briefs. I reviewed it and made the decisions.

Try it: https://zerotoasiccourse.com/fsk-radio/
```
