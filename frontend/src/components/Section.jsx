import { motion } from "framer-motion";

export default function Section({ eyebrow, title, description, children, id }) {
  return (
    <section id={id} className="mt-11">
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
        className="flex justify-between items-end mb-4.5 flex-wrap gap-2.5"
      >
        <div>
          <div className="text-[11px] tracking-widest uppercase text-amber font-semibold mb-1.5">{eyebrow}</div>
          <h2 className="display text-xl sm:text-2xl font-semibold">{title}</h2>
          {description && <p className="text-[13px] text-text-dim max-w-xl mt-1.5">{description}</p>}
        </div>
      </motion.div>
      {children}
    </section>
  );
}
