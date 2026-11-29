<!-- The explainer's words, one section per page in tour order. Edit here, or press e on the page
     (served by docs/explainer/edit.py) to type into it. Format and placeholders: textfile.py. -->

## intro
name: An FSK radio on a tiny open-source chip
short: The idea
cap: A 433 MHz FSK transceiver in four Tiny Tapeout tiles: no crystal, no inductors, just a ring oscillator and the RP2350 on the demo board.

My second radio chip, and this time it talks properly: frequency-shift keying (FSK) in both directions, on a 2 × 2 Tiny Tapeout analog tile on GlobalFoundries' 180 nm process (GF180MCU).

There are no inductors and no crystal on the chip. A ring of five inverters makes the 433.92 MHz carrier, the transmitter drives a wire dipole with it, and the receiver uses the same ring to mix the incoming signal down to almost nothing. The RP2350 on the demo board does the digital work: tuning, decoding and framing.

The circuits, layout, simulations and these words were done by generative AI agents working from my briefs, with me reviewing the results and making the design decisions.

Everything on these pages is simulation. The chip hasn't been made yet, so treat every number as a prediction.

## fsk
name: Sending bits as two frequencies
short: FSK
sub: 2-level frequency-shift keying
cap: A 1 is the carrier 100 kHz high, a 0 is 100 kHz low. The amplitude never changes, so the transmitter can run flat out.

My first radio used on-off keying: carrier on for a 1, off for a 0. This one keeps the carrier on all the time and moves its frequency instead.

A 1 sends 433.92 MHz + 100 kHz, a 0 sends 433.92 MHz − 100 kHz. At 50 kbit/s each bit lasts 20 µs, about 8,700 carrier cycles.

The shift is tiny: 100 kHz is 0.02 % of the carrier. The lower plot exaggerates it so you can see it at all.

Because the carrier is always on, the transmitter's drivers can run at full swing, and the receiver can ignore how loud the signal is: it only has to work out which way the frequency moved.

## mixer
name: How a mixer works
short: The mixer
sub: Chopping the carrier with the LO
cap: The mixer's switches swap the two antenna wires at the LO rate. Chopping the carrier like that leaves a slow signal at the difference of the two frequencies.

433.92 MHz is too fast to filter sharply or amplify a lot on this process, so the receiver first moves the signal down.

The mixer is four switches, driven by the ring oscillator (the local oscillator, LO). For half of each cycle they pass the antenna's two wires straight through, for the other half they swap them: the signal is multiplied by +1, −1, +1, the square wave in the plot.

With the signal and the LO at nearly the same frequency, the chopping stays in step with the carrier for a while, then drifts out of step, so the product is mostly positive, then mostly negative. A low-pass filter averages it into one slow cycle at the difference frequency: 100 kHz in the chip. The copy at the sum is filtered away.

Now switch the signal below the LO: the output looks the same, so one mixer can't tell a 1 from a 0. That's why the receiver has [[iq|two]].

## mix
name: Mixing it down and filtering it
short: Mixing
sub: From 433.92 MHz to ±100 kHz
cap: In the simulation: the two tones either side of 433.92 MHz come out of the mixers at ±100 kHz, slow enough to filter and amplify.

Here is the same thing in the receiver's simulation. With the LO at 433.92 MHz, a tone 100 kHz above it comes out at 100 kHz: everything moves down by 433.92 MHz but keeps its shape.

The top plot is the signal at the antenna: two tones, 100 kHz either side of the carrier, sitting on the receiver's noise floor. The lower plot is the simulated output of the [[rx_mix|I and Q mixers]]: the same two tones, now at ±100 kHz. The shaded band is what the [[rx_bb|baseband filters]] keep, 8.5 to 143 kHz.

100 kHz is slow enough that ordinary amplifiers with a few picofarads can filter it sharply and add 70 dB of gain, which would be very hard at 434 MHz on this process. Drag the received power slider down to watch the tones sink into the noise.

## iq
name: Trick 1: watch it turn
short: I / Q
sub: Zero-IF receiver, quadrature decoding
cap: Trick 1: mix the signal with the ring's own frequency and what's left is a slow arrow that turns one way for a 1 and the other way for a 0.

The receiver multiplies the incoming signal by the ring oscillator itself (the local oscillator, LO). What comes out is the difference: ±100 kHz, a slow signal the chip can filter and amplify easily. This is called zero intermediate frequency, or zero-IF.

But +100 kHz and −100 kHz look the same on one wire. So there are two mixers, I and Q, fed from two points on the ring 72° apart. Plotted against each other, I and Q make an arrow that turns: anticlockwise for a 1, clockwise for a 0.

Two limiters keep only the sign of I and Q, so the chip sends just two bits to the RP2350: which quadrant the arrow is in. The RP2350 counts quadrant steps, +1 anticlockwise and −1 clockwise, and the sign of each bit's count is the bit.

The first bit is a preamble while the filters settle. Every run includes the receiver's own noise. Drag the received power slider at the top to the left. At −70 dBm the signal is so strong that the baseband amplifiers clip, so the circle squares off: that's fine, since only the signs matter. Around −100 dBm it is a clean circle, and as the signal gets weaker the noise makes it wobble, then stumble: at −115 dBm one bit in seven comes out wrong.

## tune
name: Trick 2: no crystal, so count and correct
short: Tuning
sub: Coarse code, medium DAC and sigma-delta, servoed by the RP2350
cap: Trick 2: the ring could be anywhere from 200 to 750 MHz. The RP2350 counts a divided copy and nudges a DAC until it sits on 433.92 MHz.

A ring oscillator's frequency depends on the process, the temperature and the supply, so it has to be tuned on every chip. Getting the frequency right matters far more here than for the OOK radio, because the receiver mixes with the ring. In the receiver model, being 50 kHz off costs less than 2 dB of sensitivity, but 100 kHz off costs about 7 dB.

Three controls set the current through the [[ring|ring]]:

A 5-bit [[cdac|coarse code]] on ui[4:0], about 20 MHz per step near 433.92 MHz.

A 10-bit [[mdac|medium DAC]] that fills in between codes in steps of about 31 kHz, plus a sigma-delta modulator that dithers one more step for 8 fractional bits, about 120 Hz.

The chip divides the carrier by 1024 onto uo[3] (423.75 kHz at 433.92 MHz). The RP2350 counts it, works out the error and writes a new word over the Serial Peripheral Interface (SPI) between packets.

## chip
name: Inside the chip
cap: Functional diagram: the receiver on top, the oscillator they share in the middle, the transmitter below, and the digital macro on the right.

Three parts share one ring oscillator. Click a block to see how it works, or step through with the arrows.

## chip:vco
sub: the ring and everything that tunes it
cap: The oscillator: a reference, two current DACs and the ring, then a level shifter and dividers.

The oscillator: a constant-gm reference, two current DACs that set the ring's current, the five-inverter ring, a level shifter that restores full swing, and the digital macro that holds the tuning word.

## ring
name: ring
sub: Current-fed ring oscillator
cap: Five inverters between VDD and a shared node, vg. The current pulled from vg sets the frequency.

Five inverters in a loop: an odd number, so it can never settle and just keeps toggling. Each inverter's delay sets the frequency.

The trick is that all five sit between VDD and a shared node, vg, instead of ground. A current DAC pulls current out of vg: more current, faster edges, higher frequency. The ring only swings from vg up to VDD, which is why the waveforms don't reach 0 V.

At code 9 the extracted ring runs at {f_ring}. Over the 32 codes it covers roughly 200 to 750 MHz, so every process corner reaches 433.92 MHz.

## cdac
name: cfed_dac
sub: 5-bit coarse current DAC
cap: The coarse code on ui[4:0] picks the ring current in binary-weighted steps: about 20 MHz per step near 433.92 MHz.

The coarse code comes straight from the input pins ui[4:0]: five binary-weighted current sources (plus a fixed base current) pull current out of the ring's vg node.

The curve is smooth and every step goes up, which is what makes a simple binary search work on the RP2350.

The coarse DAC can stay plain binary because the [[mdac|medium DAC]] covers about 1.6 coarse steps: an uneven coarse step never leaves a frequency it can't reach. The medium DAC is where matching matters: [[carry|this page]] shows why it is built as thermometer plus binary.

These are the extracted ring on its own, at block level. In the whole tile the extra wiring on the ring slows it by about 3.6 %, so the 433.92 MHz code is 10 rather than 9.

## mdac
name: mdac
sub: 10-bit medium DAC + first-order sigma-delta
cap: The medium DAC fills in between coarse codes in 31 kHz steps; the sigma-delta dithers the last step to reach about 120 Hz.

The coarse steps are about 20 MHz apart. The medium DAC adds up to about 1.6 coarse steps on top, in 1024 steps of about 31 kHz (27 to 36 kHz over the process corners).

That still isn't fine enough for every chip, so a first-order sigma-delta (ΣΔ) modulator adds one more DAC step on some clock cycles and not others. Over many cycles the average lands between two words, in 256 fractional steps.

Move the slider to change the fraction and watch how often the extra step is added. The ring averages it out: in simulation the dither leaves spurs at −58 dBc.

## carry
name: Why thermometer + binary?
short: Major carry
sub: Mismatch and the major carry in the medium DAC
cap: In a plain binary DAC one in five chips would go backwards at the major carry. The chip's 5 thermometer + 5 binary bits make that more than 4σ away.

It is built from 1023 identical current sources, and no two transistors are quite the same: each one is off by about 2.9 % at random. The dangerous step is the major carry, 511 to 512. In a plain binary DAC, the 511 units of the lower bits all switch off while the 512 units of the top bit switch on. If the top bit came out a little weak, the frequency goes backwards, and a servo hunting for the right word gets stuck.

So the top 5 bits are thermometer-coded instead: 31 identical segments of 32 units, switched on one after another. The worst step now swaps one segment for the 31 units of the 5 binary bits below it, about 0.23 of a step of random error. Going backwards would take more than a 4σ error, and none of 900 Monte Carlo runs in SPICE did. Try the three ways of building it, and draw a few new chips.

The explorer is a model: the same 1023 unit currents with the PDK's mismatch, added up the way each design would. The SPICE Monte Carlo on the real circuit agrees: no backwards step in 900 runs.


## fine
name: tx_fine (digital)
sub: SPI registers, sigma-delta and FSK
cap: The digital macro: the RP2350 writes the tuning word over SPI, and ui[7] adds or subtracts the FSK deviation.

The digital macro holds the tuning word and does FSK. The RP2350 writes it over SPI on uio[0:3] (16-bit frames, address and data).

With FSK enabled, the data pin ui[7] adds FSK_DEV to the word for a 1 and subtracts it for a 0. The deviation is in DAC steps with 8 fractional bits, so ±100 kHz is about ±3.2 steps. The frequency follows within about 0.26 µs.

It also gates the clocks so the macro is quiet when nothing changes, since the 25 MHz clock otherwise shows up as a spur on the carrier, and holds RX_EN and the debug switch select.

## lsdiv
name: lsdiv
sub: Level shifter and ÷4 prescaler
cap: The ring only swings vg to VDD; an AC-coupled level shifter restores full 0–3.3 V swing for the transmitter, the I LO and the dividers.

The ring's nodes only swing from vg to VDD, and loading them would change the frequency. A small 2 fF coupling capacitor and a self-biased inverter turn one node into a full 0 to 3.3 V square wave, ls.

ls drives the transmitter and the receiver's I mixer. It also clocks a fast ÷4 divider, and the digital macro divides further to f/16, f/64 and f/1024 for the output pins (the pads are only clean up to about 50 MHz).

## cgm_ref
name: cgm_ref
sub: Constant-gm reference
cap: The reference current for the ring's DACs, filtered by a 1 MΩ / 20 pF RC so its noise doesn't frequency-modulate the carrier.

Makes the bias for both current DACs. Its output goes through a 1 MΩ / 20 pF low-pass filter, because any noise on the DAC current becomes noise on the ring's frequency. The reference path dominates the oscillator's frequency noise: 7 to 8 kHz rms between 1 and 10 kHz in simulation.

## dbg
name: dbg_tg
sub: Debug switches
cap: Four transmission gates put one internal node at a time onto ua[0] for a probe.

Four transmission gates, selected by the DBG_SEL register, connect one internal node at a time to the analog pin ua[0]: the I or Q baseband, the receiver bias or the old vctrl input. It is only for bring-up, if something doesn't work.

## chip:tx
sub: from the ring to the dipole
cap: The transmitter: a phase splitter and two push-pull arms in antiphase drive a two-wire dipole.

The transmitter takes the level-shifted ring signal, splits it into two opposite phases and drives each wire of a dipole from its own pin.

## tx_drv
name: tx_drv
sub: Phase splitter and two push-pull arms
cap: Two 3.3 V drivers in antiphase put about +6 dBm into the dipole. The board needs a low-pass filter for the harmonics.

The phase splitter makes two copies of ls exactly opposite in phase. Each drives a tapered chain of inverters, each about 4 times bigger than the last, ending in a final stage big enough to drive a pin and a wire antenna.

One arm drives ua[3], the other ua[2]. In antiphase, the voltage across the dipole is twice what one pin swings. The simulation gives {p_tx} at the fundamental into a 73 Ω dipole model, through the chip's pads.

The output is close to a square wave, so it is rich in odd harmonics: the 3rd harmonic is only 14 dB below the carrier. A small low-pass filter on the board (5 parts per wire) takes it below −55 dBc in simulation. This is an experimental, uncertified transmitter: start with a cable and an attenuator, and check your local rules.

## chip:rx
sub: from the dipole to two bits
cap: The receiver: LNA, two mixers on the ring's taps, baseband filters and limiters, then the RP2350 counts quadrant steps.

The receiver amplifies the antenna signal, mixes it with two phases of the ring, filters what's left and turns each arm into one bit for the RP2350.

## rx_lna
name: rx_lna
sub: Low-noise amplifier
cap: Two differential stages, one second stage per mixer. The noise figure, antenna to comparator, is 7.3 dB.

The first stage sets the noise of the whole receiver: a differential pair of wide transistors with 3 mA of current, self-biased at its inputs so the pins need only a DC block.

It then splits into two second stages, one for each mixer, so the I and Q mixers don't disturb each other.

From the antenna to one LNA output the gain is {lna_gain} at 433.92 MHz. The sharp steps in its output are the mixers' switches kicking a little charge back every time the LO changes. That kick is at the LO frequency, so after the mixer it is mostly a DC offset, which the baseband's high-pass removes. The receiver's noise figure is 7.3 dB, and a good part of it is the pin itself: the pad's switch and routing add 26 to 97 Ω and about 7.7 pF per side.

## rx_lo
name: rx_lo
sub: The two local oscillator phases
cap: A five-inverter ring has no 90° node: the I and Q LOs come from taps 72° apart, and the decoder only needs 50–110°.

A textbook I/Q receiver uses LOs 90° apart. A ring of five inverters only has nodes 72° apart (360 / 5), so that is what we use.

The I LO comes from ls, the same level shifter as the transmitter. The Q LO comes from a2 through its own copy of the level shifter, laid out as a mirror image so both see the same load. On the extracted tile they are 72.9° apart.

The quadrature counter doesn't need exactly 90°: anything from about 50° to 110° still gives the arrow a clear direction.

## rx_mix
name: rx_mix
sub: Passive switching mixers, I and Q
cap: Transmission gates switch the RF onto the baseband nodes at the LO rate: what's left is the ±100 kHz difference.

Each mixer is four transmission gates that swap the two RF wires over at the LO rate. Swapping a signal at its own frequency turns it into its difference from the LO: 433.92 MHz + 100 kHz becomes a 100 kHz tone.

The mixers are passive, so they draw no current and add little noise. Capacitors on their outputs remove what is left of the carrier.

At −70 dBm the mixer output is only a few millivolts, and at the sensitivity limit tens of microvolts, so the baseband amplifiers come next.

## rx_bb
name: rx_bb
sub: Baseband amplifier and band-pass filter
cap: Three stages of gain, about 70 dB, with a band-pass from 8.5 to 143 kHz: it keeps ±100 kHz and removes DC offsets.

Three differential stages give about 70 dB of gain (over 3,000×). Their loads and capacitors make a low-pass at about 143 kHz, which removes noise above the signal.

Between the stages are coupling capacitors with very large pseudo-resistors (transistors biased off), a high-pass at about 8.5 kHz. That stops DC offsets from building up through so much gain, which in a zero-IF receiver would otherwise swamp the signal.

The high-pass has a cost: after a big change it takes about 1 ms to recover, so the firmware waits 2 ms after the receiver turns on or the transmitter stops.

## rx_lim
name: rx_lim
sub: Limiter and comparator with hysteresis
cap: Each arm becomes one bit: q_i on uo[4], q_q on uo[5]. A little hysteresis stops the noise from chattering it.

One more stage of gain, then a comparator with a little hysteresis turns each baseband arm into a clean digital bit on an output pin: q_i on uo[4] and q_q on uo[5].

The hysteresis is about a third of the noise at the comparator: enough to stop most chatter near zero crossings, small enough not to lose weak signals.

Only the signs survive, which is all the decoder needs: together q_i and q_q say which quadrant the I/Q arrow is in.

## rx_dec
name: decoder (RP2350)
short: decoder
sub: Quadrature counter, off chip
cap: The RP2350 counts quadrant steps: about 8 per bit, one way for a 1 and the other for a 0. The sign is the bit.

This part isn't on the chip: the RP2350's programmable I/O (PIO) watches q_i and q_q like a rotary encoder. Each quadrant step anticlockwise adds 1, clockwise takes 1 away.

At 100 kHz the arrow turns twice per 20 µs bit, four quadrants per turn, so a clean bit counts about ±8. Which sign means a 1 depends on how the I and Q wires are routed, so the decoder learns it from the preamble. Noise adds the odd backwards step, but the sign of the count stays right.

Simulated bit errors: {errs}. With the simulated noise figure, the receiver model reaches a bit error rate of 1 in 1000 at about −110 dBm at 10 kbit/s.

## more
name: More resources
short: More
cap: Everything behind these pages: the datasheet, the design notes, the schematics, the layout and how it was made.

That's the whole radio, from the ring oscillator to the bits on the RP2350.

Everything here is open source: the schematics, the layout, the simulations and the notes behind every page. The links go to the design documents in the repository.

The chip is being prepared for Tiny Tapeout's GF180MCU shuttle (ttgf26c) and hasn't been made yet. When it comes back I'll measure it against these simulations.
