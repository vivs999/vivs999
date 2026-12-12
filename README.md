# Vivaan Rochlani

I write simulation and machine-learning code. I'm a computational physics research intern at Vanderbilt University, where I run time-dependent Hartree-Fock simulations of heavy-ion fusion and write the Fortran and C++ that reduces their output to fusion observables. In independent research I built a pipeline that predicts where a marine animal lives from the structure of a single protein. I also wrote the Monte Carlo model that set the gearing of my TSA team's solar sprint car, and I lead the parametric CAD in Fusion 360 for my VEX robotics team.

I work in Python, Fortran, R, C++ and Swift, with OpenMP, scikit-learn, ESM-2, Boltz-1 and Fusion 360.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/metallothionein-dark.svg">
    <img alt="ASCII rendering of a metallothionein protein turning in place, with its zinc ions and sulfur atoms in color" src="assets/metallothionein-light.svg" width="410">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/solar-car-dark.svg">
    <img alt="ASCII rendering of the solar sprint car turning in place, from its Fusion 360 assembly" src="assets/solar-car-light.svg" width="410">
  </picture>
</p>

<p align="center"><sub>Left: the Boltz-1 zinc-bound model of metallothionein from the Antarctic icefish <i>Chionodraco rastrospinosus</i>, one of the 532 predicted structures in marine-mt-structure. Right: the 2025 solar sprint car, from its Fusion 360 assembly. Both are drawn by <a href="https://github.com/vivs999/vivs999/tree/main/tools/ascii3d">a small ASCII renderer</a>.</sub></p>

## Projects

### [marine-mt-structure](https://github.com/vivs999/marine-mt-structure)

Predicts the habitat of 145 marine species from one protein, metallothionein. A random forest on ESM-2 sequence embeddings and Boltz-1 zinc-site geometry reaches 0.870 accuracy (SD 0.011) in a cohort where the largest class holds 63% of records, and it recovers sea surface temperature at r = 0.526 (SD 0.028). The predicted zinc geometry added nothing measurable over the embeddings. A phylogenetic correction (PGLS, 139 species) cuts the habitat-temperature R² from 0.399 to 0.095, so shared ancestry explains most of that relationship, though a smaller part stays significant. The classifier itself is not corrected for ancestry.

`Python` `R` `scikit-learn` `ESM-2` `Boltz-1`

### [Senior-Solar-Sprint-Simulations](https://github.com/vivs999/Senior-Solar-Sprint-Simulations)

A Monte Carlo simulation of a Pitsco Solar Sprint car in Fortran, parallelized with OpenMP. It models motor torque, drag and friction, set the car's gearing, and predicted the real car's performance within 10%. At the 2025 TSA National Leadership Conference the car ran 4th fastest in the preliminary runs, and the team reached the national semifinals (top 16).

`Fortran` `OpenMP`

### [DS4Mouse](https://github.com/vivs999/DS4Mouse)

A native Mac menu bar app that turns a USB or Bluetooth DualShock 4 touchpad into a mouse, with remappable gestures and buttons and a command-line interface.

`Swift`
