declare module "d3-force-3d" {
  // Minimal typing for the forces we use (positional gravity keeps disconnected groups on screen).
  interface PositionForce<N> {
    (alpha: number): void;
    strength(s: number | ((n: N) => number)): PositionForce<N>;
  }
  export function forceX<N = unknown>(x?: number): PositionForce<N>;
  export function forceY<N = unknown>(y?: number): PositionForce<N>;
}
