"use client";
import clsx from "clsx";
import {
  Baby, BatteryCharging, Bed, Bike, Car, CookingPot, Dumbbell, Fan, Flame, Headphones,
  Lamp, Microwave, Package, Refrigerator, Shirt, Smartphone, Sofa, ToyBrick, Zap,
  type LucideIcon,
} from "lucide-react";

// first matching rule wins - order matters
const RULES: [RegExp, LucideIcon, string][] = [
  [/motorcycle|dirt bike|atv|off-road|vehicle|car seat/, Car, "VEHICLE"],
  [/e-?bike|bicycle|scooter|hoverboard|skateboard/, Bike, "MOBILITY"],
  [/crib|bassinet|lounger|stroller|infant|baby|toddler|teeth|pacifier|nursery/, Baby, "INFANT"],
  [/toy|puzzle|doll|plush|figurine|magnet|slime|game/, ToyBrick, "TOYS"],
  [/refrigerat|fridge|freezer|ice maker/, Refrigerator, "APPLIANCE"],
  [/microwave|oven|toaster/, Microwave, "APPLIANCE"],
  [/blender|cooker|fryer|kettle|pot\b|pan\b|kitchen|knife|grill/, CookingPot, "KITCHEN"],
  [/battery|batteries|power bank|charger|charging/, BatteryCharging, "POWER"],
  [/heater|fireplace|candle|lighter|fuel|torch|stove/, Flame, "HEAT"],
  [/\bfan\b|fans\b/, Fan, "APPLIANCE"],
  [/phone|tablet|laptop|computer/, Smartphone, "ELECTRONICS"],
  [/headphone|earbud|speaker/, Headphones, "AUDIO"],
  [/lamp|light|bulb|lantern/, Lamp, "LIGHTING"],
  [/bed rail|\bbeds?\b|mattress|bunk/, Bed, "SLEEP"],
  [/sofa|chair|dresser|furniture|\btables?\b|cabinet|shelf/, Sofa, "FURNITURE"],
  [/shirt|cloth|pajama|hoodie|jacket|garment|sweater/, Shirt, "APPAREL"],
  [/helmet|treadmill|dumbbell|fitness|exercise|weight|hangboard|climbing/, Dumbbell, "FITNESS"],
  [/detector|alarm|outlet|extension|cord|electric|plug/, Zap, "ELECTRICAL"],
];

export function categorize(text: string) {
  const t = (text || "").toLowerCase();
  for (const [re, Icon, label] of RULES) if (re.test(t)) return { Icon, label };
  return { Icon: Package, label: "PRODUCT" };
}

type Props = {
  text: string;
  tone?: "danger" | "caution" | "muted";
  size?: "sm" | "md" | "lg";
  code?: string;
};

export function ProductArt({ text, tone = "muted", size = "md", code }: Props) {
  const { Icon, label } = categorize(text);
  const box = { sm: "h-16 w-16", md: "h-24 w-24", lg: "w-full aspect-square" }[size];
  const iconSize = { sm: 26, md: 38, lg: 64 }[size];

  return (
    <div
      className={clsx("relative shrink-0 overflow-hidden rounded-sm border border-rule bg-paper", box)}
      style={{
        backgroundImage: "radial-gradient(var(--rule) 1px, transparent 1px)",
        backgroundSize: "10px 10px",
      }}
    >
      {[
        "left-1.5 top-1.5 border-l border-t",
        "right-1.5 top-1.5 border-r border-t",
        "left-1.5 bottom-1.5 border-l border-b",
        "right-1.5 bottom-1.5 border-r border-b",
      ].map((c) => (
        <span key={c} className={clsx("absolute h-2.5 w-2.5 border-muted", c)} />
      ))}

      <div className="absolute inset-0 flex items-center justify-center">
        <div
          className="flex items-center justify-center rounded-full"
          style={{
            width: iconSize * 1.9,
            height: iconSize * 1.9,
            background: `color-mix(in srgb, var(--${tone}) 10%, transparent)`,
          }}
        >
          <Icon size={iconSize} strokeWidth={1.25} style={{ color: `var(--${tone})` }} />
        </div>
      </div>

      {size !== "sm" && (
        <span className="absolute bottom-2 left-1/2 -translate-x-1/2 whitespace-nowrap font-mono text-[8px] tracking-[0.2em] text-muted">
          {code ? `NO. ${code}` : label}
        </span>
      )}
      {size === "lg" && (
        <span className="absolute left-3 top-2.5 font-mono text-[8px] tracking-[0.2em] text-muted">{label}</span>
      )}
    </div>
  );
}
