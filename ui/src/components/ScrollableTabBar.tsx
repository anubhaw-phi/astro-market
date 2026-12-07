import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';

interface ScrollableTabBarProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
  scrollStep?: number;
}

/**
 * Horizontal scrollable tab container with dynamic, modern < and > scroll buttons
 * that appear only on the side(s) where overflow content exists.
 */
export const ScrollableTabBar: React.FC<ScrollableTabBarProps> = ({
  children,
  className = '',
  style,
  scrollStep = 180,
  ...rest
}) => {
  const scrollerRef = useRef<HTMLDivElement>(null);
  const [canLeft, setCanLeft] = useState(false);
  const [canRight, setCanRight] = useState(false);

  const updateScrollState = useCallback(() => {
    const el = scrollerRef.current;
    if (!el) return;
    const { scrollLeft, scrollWidth, clientWidth } = el;
    setCanLeft(scrollLeft > 2);
    setCanRight(scrollLeft + clientWidth < scrollWidth - 2);
  }, []);

  useEffect(() => {
    const el = scrollerRef.current;
    if (!el) return;
    updateScrollState();
    const ro = new ResizeObserver(updateScrollState);
    ro.observe(el);
    window.addEventListener('resize', updateScrollState);
    return () => {
      ro.disconnect();
      window.removeEventListener('resize', updateScrollState);
    };
  }, [updateScrollState, children]);

  const scrollByAmount = (delta: number) => {
    scrollerRef.current?.scrollBy({ left: delta, behavior: 'smooth' });
  };

  return (
    <div
      style={{
        position: 'relative',
        display: 'flex',
        alignItems: 'center',
        minWidth: 0,
        maxWidth: '100%',
      }}
    >
      {canLeft && (
        <button
          type="button"
          aria-label="Scroll tabs left"
          onClick={() => scrollByAmount(-scrollStep)}
          className="tab-scroll-btn tab-scroll-btn-left"
        >
          <ChevronLeft size={14} strokeWidth={2.2} />
        </button>
      )}
      <div
        ref={scrollerRef}
        onScroll={updateScrollState}
        className={`scrollable-tablist ${className}`.trim()}
        style={{
          overflowX: 'auto',
          scrollbarWidth: 'none',
          msOverflowStyle: 'none',
          scrollBehavior: 'smooth',
          ...style,
        }}
        {...rest}
      >
        {children}
      </div>
      {canRight && (
        <button
          type="button"
          aria-label="Scroll tabs right"
          onClick={() => scrollByAmount(scrollStep)}
          className="tab-scroll-btn tab-scroll-btn-right"
        >
          <ChevronRight size={14} strokeWidth={2.2} />
        </button>
      )}
    </div>
  );
};
