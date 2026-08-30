import { motion, AnimatePresence } from "framer-motion";

function Flap({ char }) {
  const isDot = char === ".";
  return (
    <div
      className={`relative flex items-center justify-center rounded-md border font-mono font-bold
        ${isDot
          ? "w-3.5 h-14 border-none text-2xl text-text-mute"
          : "w-10 sm:w-14 h-14 sm:h-[78px] bg-navy-0 border-border text-2xl sm:text-4xl text-amber shadow-[inset_0_0_0_1px_rgba(245,166,35,0.06)]"
        }`}
    >
      {!isDot && (
        <span className="absolute left-0 right-0 top-1/2 h-px bg-border" />
      )}
      <AnimatePresence mode="popLayout">
        <motion.span
          key={char}
          initial={{ rotateX: 90, opacity: 0 }}
          animate={{ rotateX: 0, opacity: 1 }}
          exit={{ rotateX: -90, opacity: 0 }}
          transition={{ duration: 0.45, ease: [0.2, 0.8, 0.3, 1] }}
          className="inline-block"
        >
          {char}
        </motion.span>
      </AnimatePresence>
    </div>
  );
}

export default function SplitFlapIndex({ value }) {
  const str = value != null ? value.toFixed(2) : "---.--";
  return (
    <div className="flex gap-1.5 items-end">
      {str.split("").map((ch, i) => (
        <Flap key={i} char={ch} />
      ))}
    </div>
  );
}
