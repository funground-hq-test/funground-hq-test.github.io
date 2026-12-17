---
title: New things we're making
hide: [navigation, toc]
---

# New things we're making

Three new parts of funground, each with its own examples and lessons. They are not released, and names may still
change. This page is on the test site only.

[Solids](#solids-things-you-can-print) · [Circuits](#circuits-a-bench-in-code) · [Physics](#physics-things-that-fall-roll-and-learn)

## Solids: things you can print

Draw a shape in code, give it a thickness, cut holes in it, and save a file for a 3D printer.

<div class="fg-new">
![A phone standing on a printed stand, and the stand's parts laid flat for printing](solids/phone_stand.png "A phone stand in parts that fit together")
![A blue box and its yellow lid](solids/parametric_box.png "A box and its lid: change one number and both change")
![A tall green vase with twisted sides](solids/twisted_vase.png "A twisted vase")
![A drawing of a moon over hills beside the same picture as a thin relief](solids/moon_lithophane.png "A picture that shows when light comes through it")
![A house, and the same house cut open to show its floors and stairs](solids/house_section.png "A house, and a cut through the middle of it")
![A round coaster full of holes, and its outline](solids/noise_coaster.png "A coaster with holes placed by noise")
</div>

```py
import funground as f
from funground import solid

f.text_size(12)
f.text_align("center", "center")
tag = (solid.box(50, 22, 3).move(-25, -11, 0)
       - solid.cylinder(5, 3).move(-20, 0, -1)
       + solid.extrude(f.text_path("Asha", 0, 0), 2).move(0, 0, 3))
tag.save("tag.3mf")                                # open this in your slicer
```

![Four steps of a name tag: a plate, a hole, letters, the finished tag](solids/learn_steps.png "The name tag, step by step")

**Where it runs:** on a computer. Not in Play yet. **Read more:** [the solids pages](https://github.com/funground-hq/funground/tree/main/docs/solid)
· [the examples](https://github.com/funground-hq/funground/tree/main/examples/make/solid)

## Circuits: a bench in code

Build a circuit in a few lines and wire it to a pretend Arduino. Every volt and milliamp is worked out, not drawn. When
something is wrong, the bench says what and why.

<div class="fg-new">
![A bench with a light sensor, two resistors and a yellow LED that glows, and a graph of two voltages](circuits/night_light.png "A night light: it is dark, so the LED is on")
![Three mistakes marked in red and yellow, with a sentence about each](circuits/mistakes.png "What went wrong? No resistor, an LED the wrong way round, a loose wire")
![A knob's reading drawn as a purple circle beside the bench](circuits/knob.png "A knob on A0 changes a colour")
![A capacitor charging, as a rising curve on a graph](circuits/capacitor.png "A capacitor takes time to fill")
![A small blue screen that says Hello, world](circuits/bench_lcd.png "Words on a small screen")
![A grey case for the night light, and its orange lid](circuits/night_light_case.png "A case for the night light, made with solids")
</div>

```py
import funground as f
import funground_circuits as circuits

c = circuits.Circuit("Night light")
nano = circuits.Nano(c)
c.light_sensor("5V", "A0", lux=300)                # more light, higher A0
c.resistor("A0", "GND", 10_000)
c.resistor("D9", "a", 220)
c.led("a", "GND", color="yellow")
bench = circuits.Bench(nano, scope=["A0", "a"])


def setup():
    f.size(960, 600)


def draw():
    nano.write(9, nano.analog_read("A0") < 512)    # dark? light the LED
    bench.update()
    bench.draw()


f.run()
```

**Where it runs:** on a computer. Not in Play yet. **Read more:** [the lessons](https://github.com/funground-hq/funground-circuits/tree/main/docs/learn)
· [the examples](https://github.com/funground-hq/funground-circuits/tree/main/examples)

## Physics: things that fall, roll and learn

Give shapes weight, bounce and joints, in 2D or 3D. Make a game with them, or let a program learn to balance a pole.

<p><a class="fg-btn fg-btn--run" href="../funground-physics/web/demo.html">Open the 3D demo</a></p>

Pick shapes up and throw them, here in your browser. The first time takes a little while, because Python is downloaded.

<div class="fg-new">
![Coloured blocks, balls and rings in a heap on a tiled floor](physics/browser_demo.png "The 3D demo")
![A pinball table in play](physics/08_pinball.gif "Pinball")
![A small red car on green hills](physics/06_hill_car.png "A car that climbs hills")
![A bridge of planks that sags under three boxes](physics/05_bridge.png "A bridge that can break")
![A cup, a nut and a gear on a tiled floor](physics/11_printed_parts.png "Parts made with solids, dropped on the floor")
![A pole balanced on a cart, with a chart of scores that go up](physics/15_train_balance.png "A program learns to balance a pole")
</div>

```py
import funground as f
from funground_physics import World

world = World(gravity=9.8)                         # 50 pixels make one metre


def setup():
    f.size(600, 400)
    world.walls(f.width, f.height)
    world.ball(300, 80, 40, bounce=0.8)


def draw():
    f.background("ivory")
    world.update()
    world.draw()


f.run()
```

**Where it runs:** on a computer, and the 3D demo in a browser. Not in Play yet. **Read more:**
[the learner's guide](https://github.com/funground-hq/funground-physics/tree/main/docs/learn)
· [the examples](https://github.com/funground-hq/funground-physics/tree/main/examples)

<style>
.fg-new { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 15rem), 1fr)); gap: 1rem; margin: 1rem 0; }
.fg-new figure { margin: 0; width: auto; max-width: none; display: flex; flex-direction: column; border: 1.5px solid var(--dot); border-radius: 8px; overflow: hidden; background: var(--paper-raised); }
.fg-new figure img { width: 100%; height: 11rem; object-fit: contain; background: #fff; margin: 0; }
.fg-new figcaption { margin: 0; max-width: none; padding: 8px 10px; font-size: 0.75rem; line-height: 1.4; font-style: normal; text-align: left; color: var(--ink); }
</style>
