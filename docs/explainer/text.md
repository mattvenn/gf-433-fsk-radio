<!-- The explainer's words, one section per page in tour order. Edit here, or press e on the page (on the claude.ai
     copy, or served by docs/explainer/edit.py) to type into it. Format and placeholders: textfile.py.
     Style: Matt's voice (first person where it is his view, plain and factual, concrete numbers), every acronym expanded
     at first use, British spelling, a spaced hyphen rather than an em dash. -->

## intro
name: An FSK radio on a tiny open-source chip
short: The idea
cap: A 433 MHz FSK radio in four Tiny Tapeout tiles. There is no crystal and no inductor: a ring oscillator makes the carrier, and the RP2350 on the demo board does the digital work.

This is my second radio chip, it sends and receives with frequency-shift keying (FSK) at 433.92 MHz, on a 2 × 2 block of Tiny Tapeout analog tiles on GlobalFoundries' 180 nm process (GF180MCU).

There are no inductors and no crystal on the chip. A ring of five inverters makes the carrier. The transmitter drives a wire dipole antenna with it, and the receiver uses the same ring to bring the incoming signal down to a low frequency. The RP2350 microcontroller on the demo board does the digital work: tuning, decoding and framing.

Generative AI agents did the circuit design, the layout, the simulations and helped with these words, working from my briefs. I reviewed the results and made the design decisions.

All the graphs and numbers on these pages come from simulations.

## fsk
name: Sending bits as two frequencies
short: FSK
sub: Two-level frequency-shift keying
cap: A 1 is the carrier moved up by 100 kHz and a 0 is the carrier moved down by 100 kHz. The amplitude never changes.

My [first radio chip](https://zerotoasiccourse.com/radio/) used on-off keying (OOK): carrier on for a 1, off for a 0. This one keeps the carrier on all the time and moves its frequency instead.

A 1 is sent at 433.92 MHz + 100 kHz and a 0 at 433.92 MHz − 100 kHz. At 50 kbit/s each bit lasts 20 µs, which is about 8,700 cycles of the carrier.

The shift is tiny - 100 kHz is 0.02 % of the carrier - so the lower plot exaggerates it to make it visible.

Keeping the carrier on has two benefits. The transmitter can run at full swing all the time, and the receiver doesn't care how strong the signal is. It only has to work out which way the frequency moved.

## mixer
name: How a mixer works
short: The mixer
sub: Chopping the carrier with the local oscillator
cap: The mixer's switches swap the two antenna wires at the local oscillator's rate. What is left is a slow signal at the difference between the two frequencies.

At 433.92 MHz the signal is too fast to filter sharply on chip, and costly to amplify on this process, so the receiver first moves it down to a low frequency.

The mixer is four switches driven by the ring oscillator, which in a receiver is called the local oscillator (LO). For half of each LO cycle the switches pass the LNA's two outputs straight through, and for the other half they swap them. That multiplies the signal by +1, −1, +1 and so on: the square wave in the plot.

The signal and the LO are at nearly the same frequency, so the switching stays in step with the carrier for a while and then drifts out of step. The product is mostly positive for a while, then mostly negative. A low-pass filter averages it into one slow cycle at the difference frequency, 100 kHz in this chip. The copy at the sum of the two frequencies is filtered away.

Now set the signal below the LO. The output of one mixer looks the same, so one mixer can't tell a 1 from a 0. That's why the receiver has [[iq|two]].

## mixer:freq

At 433.92 MHz the signal is too fast to filter sharply on chip, and costly to amplify on this process, so the receiver first moves it down to a low frequency.

The mixer is four switches driven by the ring oscillator, which in a receiver is called the local oscillator (LO). For half of each LO cycle the switches pass the LNA's two outputs straight through, and for the other half they swap them. That multiplies the signal by a square wave, the one in the plot. A square wave is a cosine at the LO frequency, plus weaker cosines at three, five and more times the LO.

Multiplying two cosines makes two new ones: one at the difference of their frequencies and one at the sum. The signal and the LO are only 100 kHz apart, so the difference lands at 100 kHz, low enough to filter and amplify easily. The sum, near 868 MHz, is removed by a low-pass filter. The LO's weaker copies at three and five times its frequency would only pick up signals far away from 433.92 MHz.

Now set the signal 100 kHz below the LO. The difference is now −100 kHz, but a cosine looks the same at a negative frequency as at a positive one, so one mixer can't tell a 1 from a 0. That's why the receiver has [[iq|two]].

## mix
name: Mixing it down and filtering it
short: Mixing
sub: From 433.92 MHz to ±100 kHz
cap: In the receiver, the two tones either side of 433.92 MHz come out of the mixers at ±100 kHz, slow enough to filter and amplify.

The mixer shifts everything near 433.92 MHz down by the LO frequency. The tone 100 kHz above the LO comes out at +100 kHz, the tone 100 kHz below comes out at −100 kHz, and the noise around them moves down too.

The top plot is the signal at the antenna: two tones, 100 kHz either side of the carrier, sitting on the receiver's noise floor. The lower plot is the output of the [[rx_mix|I and Q mixers]], the same two tones now at ±100 kHz. The shaded band is what the [[rx_bb|baseband filters]] keep, 8.5 to 143 kHz.

At 100 kHz, ordinary amplifiers with a few picofarads of capacitance can filter sharply and add 70 dB of gain. That would be very hard at 434 MHz on this process. Drag the received power slider down and watch the tones sink into the noise.

## iq
name: Which way is it turning?
short: I / Q
sub: Zero-IF receiver with quadrature decoding
cap: With two mixers fed 72° apart, the slow signal becomes an arrow that turns one way for a 1 and the other way for a 0.

Mixing with an LO at the carrier frequency leaves the signal at ±100 kHz. A receiver that mixes straight down to near 0 Hz like this is called a zero intermediate frequency, or zero-IF, receiver.

On one wire, +100 kHz and −100 kHz look the same. So there are two mixers, I (in-phase) and Q (quadrature), fed from two points on the ring 72° apart. Plot I against Q and you get an arrow that turns: anticlockwise for a 1 and clockwise for a 0.

Two limiters keep only the sign of I and of Q, so the chip sends just two bits to the RP2350, which together say which quadrant the arrow is in. The RP2350 counts quadrant steps, +1 anticlockwise and −1 clockwise, and the sign of each bit's count is the bit.

The first bit is a preamble, sent while the filters settle. The receiver's own noise is included at every power level, so drag the received power slider to the left and watch what happens. At −70 dBm (dB relative to 1 mW) the signal is so strong that the baseband amplifiers clip and the circle squares off. That doesn't matter, because only the signs count. At around −100 dBm it is a clean circle. Weaker than that, the noise makes it wobble and then stumble, and at −115 dBm one bit in seven comes out wrong.

## tune
name: No crystal, so count and correct
short: Tuning
sub: Coarse code, medium DAC and sigma-delta, steered by the RP2350
cap: The ring could run anywhere from 200 to 750 MHz. The RP2350 counts a divided-down copy and adjusts a DAC until it sits on 433.92 MHz.

A ring oscillator's frequency depends on the process, the temperature and the supply voltage, so it has to be tuned on every chip. It matters much more here than in my [on-off keying radio](https://zerotoasiccourse.com/radio/), because the receiver mixes with the ring. In the receiver model, being 50 kHz off costs less than 2 dB of sensitivity, but 100 kHz off costs about 7 dB.

Three controls set the current through the [[ring|ring]]:

A 5-bit [[cdac|coarse code]] on the Tiny Tapeout input pins **ui[4:0]**, about 20 MHz per step near 433.92 MHz.

A 10-bit [[mdac|medium DAC]] (digital-to-analog converter) that fills in between codes in steps of about 31 kHz, plus a sigma-delta modulator that adds 8 fractional bits, steps of about 120 Hz.

The chip divides the carrier by 1024 onto the output pin **uo[3]**, giving 423.75 kHz at 433.92 MHz. The RP2350 counts it, works out the error and writes a new word over the Serial Peripheral Interface (SPI) between packets.

## chip
name: Inside the chip
cap: The functional diagram: the receiver on top, the oscillator they share in the middle, the transmitter below and the digital macro on the right.

Three parts share one ring oscillator. Click a block to see how it works, or step through with the arrows.

## chip:vco
sub: The ring and everything that tunes it
cap: The oscillator: a bias reference, two current DACs and the ring, then a level shifter and dividers.

The oscillator is a constant-gm (constant transconductance) bias reference, two current DACs that set the ring's current, the five-inverter ring, a level shifter that restores full swing, and the digital macro that holds the tuning word.

## ring
name: ring
sub: Current-fed ring oscillator
cap: Five inverters between VDD and a shared node, vg. The current pulled out of vg sets the frequency.

Five inverters in a loop. With an odd number the loop can never settle, so it keeps toggling, and the delay of each inverter sets the frequency.

Instead of going to ground, all five inverters sit between the supply, VDD, and a shared node, **vg**. A current DAC pulls current out of **vg**: more current gives faster edges and a higher frequency. The ring only swings from **vg** up to VDD, which is why the waveforms don't reach 0 V.

With the capacitance extracted from its layout, the ring runs at {f_ring} at code 9. Over the 32 codes it covers about 200 to 750 MHz, so every process corner can reach 433.92 MHz.

## cdac
name: cfed_dac
sub: 5-bit coarse current DAC
cap: The coarse code on ui[4:0] sets the ring current in binary-weighted steps, about 20 MHz per step near 433.92 MHz.

The coarse code comes straight from the input pins **ui[4:0]**. Five binary-weighted current sources, plus a fixed base current, pull current out of the ring's **vg** node.

The curve is smooth and every step goes up, so a simple binary search on the RP2350 can find the right code.

The coarse DAC can stay plain binary because the [[mdac|medium DAC]] covers about 1.6 coarse steps, so an uneven coarse step never leaves a frequency it can't reach. Matching matters in the medium DAC instead, and [[carry|this page]] shows why it is built as thermometer plus binary.

These results are for the ring on its own, extracted from its layout. In the whole tile the extra wiring on the ring slows it by about 3.6 %, so the 433.92 MHz code is 10 rather than 9.

## mdac
name: mdac
sub: 10-bit medium DAC plus first-order sigma-delta
cap: The medium DAC fills in between coarse codes in 31 kHz steps, and the sigma-delta dithers the last step to reach about 120 Hz.

The coarse steps are about 20 MHz apart. The medium DAC adds up to about 1.6 coarse steps on top, in 1024 steps of about 31 kHz (27 to 36 kHz across the process corners).

That still isn't fine enough for every chip, so a first-order sigma-delta (ΣΔ) modulator adds one more DAC step on some clock cycles and not on others. Averaged over many cycles, the word lands between two steps, in 256 fractional steps.

Move the slider to change the fraction and watch how often the extra step is added. The ring averages it out, and the dither leaves spurs at −58 dBc (dB relative to the carrier).

## carry
name: Why thermometer plus binary?
short: Major carry
sub: Mismatch and the major carry in the medium DAC
cap: Built as plain binary, about one chip in five would go backwards at the major carry. With 5 thermometer and 5 binary bits, that would need an error of more than 4σ.

The medium DAC is built from 1023 identical current sources, and no two transistors come out quite the same: each one is off by about 2.9 % at random. The risky step is the major carry, from 511 to 512. In a plain binary DAC, the 511 units of the lower bits all switch off as the 512 units of the top bit switch on. If the top bit came out a little weak, the frequency goes backwards, and the servo hunting for the right word can get stuck.

So the top 5 bits are thermometer-coded instead: 31 identical segments of 32 units, switched on one after another. The worst step now swaps one segment for the 31 units of the 5 binary bits below it, with about 0.23 of a step of random error. Going backwards would need an error of more than 4σ. Try the three ways of building it, and press the **New Mismatch** button to see how it affects different chips.

The explorer is a model: the same 1023 unit currents with the mismatch from the process design kit (PDK), added up the way each design would. A Monte Carlo run of the real circuit in SPICE, with random mismatch in each of 900 runs, agrees: no run had a backwards step.

## fine
name: tx_fine (digital)
sub: SPI registers, sigma-delta and FSK
cap: The digital macro: the RP2350 writes the tuning word over SPI, and ui[7] adds or subtracts the FSK deviation.

The digital macro holds the tuning word and does the FSK. The RP2350 writes to it over SPI on **uio[0:3]**, in 16-bit frames of address and data.

With FSK on, the data pin **ui[7]** adds **FSK_DEV** to the word for a 1 and subtracts it for a 0. The deviation is in DAC steps with 8 fractional bits, so ±100 kHz is about ±3.2 steps. The frequency follows within about 0.26 µs.

It also stops its clocks when nothing is changing, because the 25 MHz clock would otherwise show up as a spur on the carrier. And it holds the RX_EN and debug-select registers.

## lsdiv
name: lsdiv
sub: Level shifter and ÷4 prescaler
cap: The ring only swings from vg to VDD, so an AC-coupled level shifter restores a full 0 to 3.3 V swing for the transmitter, the I LO and the dividers.

The ring's nodes only swing from **vg** to VDD, and loading them would change the frequency. A 2 fF coupling capacitor and a self-biased inverter turn one node into a full 0 to 3.3 V square wave, called **ls**.

**ls** drives the transmitter and the receiver's I mixer. It also clocks a fast ÷4 divider, and the digital macro divides further to f/16, f/64 and f/1024 for the output pins. The pads are only clean up to about 50 MHz, so the carrier itself can't go out on a digital pin.

## rx_lsq
name: rx_lsq
sub: The Q local oscillator's level shifter
cap: A copy of lsdiv's level shifter on ring node a2, laid out as its mirror image against the ring, makes the full-swing Q local oscillator.

The receiver's Q local oscillator (LO) comes from ring node **a2**, 72° after **a0**. Like **a0**, **a2** only swings from **vg** up to VDD, so it needs its own level shifter to make a full 0 to 3.3 V square wave for the Q LO buffer.

It is a copy of lsdiv's level shifter, laid out as a mirror image of it right against the ring, so the two ring taps carry the same load and the I and Q LOs stay 72° apart: 72.9° in the whole tile. A header transistor turns it off when the receiver is off.

## cgm_ref
name: cgm_ref
sub: Constant-gm reference
cap: The reference current for the ring's DACs, filtered by a 1 MΩ, 20 pF RC filter so its noise doesn't move the carrier's frequency.

This makes the bias current for both current DACs. Its output goes through a 1 MΩ, 20 pF resistor-capacitor (RC) low-pass filter, because any noise on the DAC current becomes noise on the ring's frequency. Even so, the reference path is the main source of the oscillator's frequency noise: 7 to 8 kHz root mean square (rms) between 1 and 10 kHz.

## dbg
name: dbg_tg
sub: Debug switches
cap: Four transmission gates put one internal node at a time onto ua[0] for a probe.

Four transmission gates, chosen by the **DBG_SEL** register, connect one internal node at a time to the analog pin **ua[0]**: the I or Q baseband, the receiver bias or the old **vctrl** input. They are only there for bring-up, in case something doesn't work.

## chip:tx
sub: From the ring to the dipole
cap: The transmitter: a phase splitter and two push-pull arms in antiphase drive a two-wire dipole.

The transmitter takes the level-shifted ring signal, splits it into two opposite phases and drives each wire of a dipole antenna from its own pin.

## tx_drv
name: tx_drv
sub: Phase splitter and two push-pull arms
cap: Two 3.3 V drivers in antiphase put about +6 dBm into the dipole. The board needs a low-pass filter for the harmonics.

The phase splitter makes two copies of **ls**, exactly opposite in phase. Each drives a tapered chain of inverters, each about 4 times bigger than the last, ending in a stage big enough to drive a pin and a wire antenna.

One arm drives **ua[3]** and the other **ua[2]**. Because they are in antiphase, the voltage across the dipole is twice what one pin swings. Through the chip's pads into a 73 Ω dipole, the transmitter gives {p_tx} at the fundamental.

The output is close to a square wave, so it is rich in odd harmonics: the 3rd harmonic is only 14 dB below the carrier. A small low-pass filter on the board, 5 parts per wire, takes it below −55 dBc. This is an experimental, uncertified transmitter, so start with a cable and an attenuator, and check your local rules before using an antenna.

## chip:rx
sub: From the dipole to two bits
cap: The receiver: a low-noise amplifier, two mixers on the ring's taps, baseband filters and limiters, then the RP2350 counts quadrant steps.

The receiver amplifies the antenna signal, mixes it with two phases of the ring, filters what's left and turns each of its two arms into one bit for the RP2350.

## rx_lna
name: rx_lna
sub: Low-noise amplifier (LNA)
cap: Two differential stages, with a second stage for each mixer. The noise figure, from the antenna to the comparator, is 7.3 dB.

The first stage sets the noise of the whole receiver. It is a differential pair of wide transistors running at 3 mA, self-biased at its inputs so the pins need only a DC-blocking capacitor.

It then splits into two second stages, one for each mixer, so the I and Q mixers don't disturb each other.

From the antenna to one LNA output the gain is {lna_gain} at 433.92 MHz. The sharp steps in the output line up with the LO edges: they happen each time the mixer switches change over. They grow with the signal, so at weak signals they are lost in the noise.

The receiver's noise figure is 7.3 dB, and a good part of it is the pin itself: the pad's switch and routing add 26 to 97 Ω and about 7.7 pF per side.

## rx_lo
name: rx_lo
sub: The two local oscillator phases
cap: A five-inverter ring has no 90° node, so the I and Q LOs come from taps 72° apart. The decoder only needs 50 to 110°.

A textbook I/Q receiver uses two LOs 90° apart. A ring of five inverters only has nodes 72° apart (360° / 5), so that is what this receiver uses.

The I LO comes from **ls**, the same level shifter as the transmitter's. The Q LO comes from ring node **a2** through its own copy of the level shifter, laid out as a mirror image so both see the same load. In the whole tile, extracted from its layout, they are 72.9° apart.

The quadrature counter doesn't need exactly 90°: anything from about 50° to 110° still gives the arrow a clear direction.

## rx_mix
name: rx_mix
sub: Passive switching mixers, I and Q
cap: Transmission gates switch the RF signal onto the baseband nodes at the LO rate, leaving the ±100 kHz difference.

Each mixer is four transmission gates that swap the two radio frequency (RF) wires over at the LO rate. Swapping a signal at almost its own frequency turns it into its difference from the LO, so 433.92 MHz + 100 kHz becomes a 100 kHz tone. [[mixer|How a mixer works]] shows this step by step, in time and in frequency.

The mixers are passive: they draw no current and add little noise. Capacitors on their outputs remove what is left of the carrier.

At −70 dBm the mixer output is only a few millivolts, and at the sensitivity limit it is tens of microvolts, so the baseband amplifiers come next.

## rx_bb
name: rx_bb
sub: Baseband amplifier and band-pass filter
cap: Three stages give about 70 dB of gain, with a band-pass from 8.5 to 143 kHz that keeps ±100 kHz and removes DC offsets.

Three differential stages give about 70 dB of gain, more than 3,000 times. Their loads and capacitors make a low-pass filter at about 143 kHz, which removes noise above the signal.

Between the stages, coupling capacitors with very large pseudo-resistors (transistors biased just off) make a high-pass filter at about 8.5 kHz. With this much gain, any DC offset would otherwise build up from stage to stage and swamp the signal, a well-known problem in zero-IF receivers.

The high-pass filter has a cost: after a big change it takes about 1 ms to recover, so the firmware waits 2 ms after the receiver turns on or the transmitter stops.

## rx_lim
name: rx_lim
sub: Limiter and comparator with hysteresis
cap: Each arm becomes one bit, q_i on uo[4] and q_q on uo[5]. A little hysteresis stops noise from making them chatter.

One more stage of gain, then a comparator with a little hysteresis, turns each baseband arm into a clean digital bit on an output pin: **q_i** on **uo[4]** and **q_q** on **uo[5]**.

The hysteresis is about a third of the noise at the comparator. That is enough to stop most chatter near the zero crossings, and small enough not to lose weak signals.

Only the signs survive, and that is all the decoder needs: together, **q_i** and **q_q** say which quadrant the I/Q arrow is in.

## rx_dec
name: decoder (RP2350)
short: decoder
sub: Quadrature counter, off chip
cap: The RP2350 counts quadrant steps, about 8 per bit, one way for a 1 and the other for a 0. The sign of the count is the bit.

This part isn't on the chip. The RP2350's programmable I/O (PIO) watches **q_i** and **q_q** like a rotary encoder: each quadrant step anticlockwise adds 1, and each step clockwise takes 1 away.

At 100 kHz the arrow turns twice in each 20 µs bit, through four quadrants per turn, so a clean bit counts about ±8. Which sign means a 1 depends on how the I and Q wires are routed, so the decoder learns it from the preamble. Noise adds the odd backwards step, but the sign of the count stays right.

Bit errors: {errs}. With its 7.3 dB noise figure, the receiver model reaches a bit error rate of 1 in 1000 at about −110 dBm at 10 kbit/s.

## more
name: More resources
short: More
cap: Everything behind these pages: the datasheet, the design notes, the schematics, the layout and how it was made.

That's the whole radio, from the ring oscillator to the bits on the RP2350.

Everything here is open source: the schematics, the layout, the simulations and the notes behind every page. The links go to the design documents in the repository.

At the time of writing, the chip has been submitted to Tiny Tapeout's [GF180MCU shuttle (ttgf26c)](https://app.tinytapeout.com/shuttles/ttgf26c) and hasn't been made yet. When it comes back I'll measure it and compare it with these simulations. [Sign up for the Zero to ASIC Course newsletter](https://www.zerotoasiccourse.com/newsletter/?utm_source=fsk_explainer) to hear how it goes.
