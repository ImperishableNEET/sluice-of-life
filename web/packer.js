/* Experimental cartridge peripheral for JSNES 3.1.0, paired with packer.py.
 * Each output tile has two bytes, written to separate SRAM planes.
 * A pair of samples arrives 16 host cycles apart. No simulated wait states.
 */
function installPacker(nes) {
  const mapper = nes.mmap;
  const ram = mapper.prgRam;
  if (!ram) throw new Error("The packer needs the MMC5 memory model");
  const write = mapper.write.bind(mapper);
  const previous = new Uint8Array(32);
  let row, column, base, phase, upper;
  mapper.write = (address, value) => {
    if (address === 0x5400) {
      const ray = value & 63;
      const wide = value & 128;
      phase = wide ? ray % 3 : -1;
      column = wide ? 2 * Math.floor(ray / 3) + (phase === 2 ? 1 : 0) : ray;
      base = value & 64 ? 512 : 0;
      row = 0;
      return;
    }
    if (address !== 0x5401) return write(address, value);
    if (row >= 32) throw new Error("Ray exceeded the sample buffer");
    if (row % 2 === 0) {
      upper = value;
    } else {
      const leftTop = phase < 0 ? upper : previous[row - 1];
      const leftBottom = phase < 0 ? value : previous[row];
      if (phase !== 0) {
        const index = base + column + (row >> 1) * 32;
        const flags = upper | value | leftTop | leftBottom;
        ram[index] = flags & 8 ? 191 : flags & 16 ? 255 : flags & 4 ? 126 : 0;
        ram[index + 1024] = (leftTop & 3) | ((upper & 3) << 2) |
          ((leftBottom & 3) << 4) | ((value & 3) << 6);
      }
      previous[row - 1] = upper;
      previous[row] = value;
    }
    row++;
  };
}
if (typeof module !== "undefined") module.exports = installPacker;
