import * as React from "react";

export type IconProps = React.SVGProps<SVGSVGElement> & {
  size?: number | string;
};

function createIcon(displayName: string, viewBox: string, content: React.ReactNode) {
  const Icon = React.forwardRef<SVGSVGElement, IconProps>(
    ({ className, strokeWidth = 2, size, ...props }, ref) => {
      const hasSizeClass = className && /\b[hw]-/.test(className);
      const resolvedClassName =
        size || hasSizeClass ? className : `h-4 w-4 ${className ?? ""}`.trim();
      return (
        <svg
          ref={ref}
          xmlns="http://www.w3.org/2000/svg"
          viewBox={viewBox}
          width={size}
          height={size}
          fill="none"
          stroke="currentColor"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
          className={resolvedClassName}
          {...props}
        >
          {content}
        </svg>
      );
    }
  );
  Icon.displayName = displayName;
  return Icon;
}

export const AlertCircle = createIcon("AlertCircle", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><circle cx="12" cy="12" r="10"/><path d="M12 8v4m0 4h.01"/></g></>));
export const AlertTriangle = createIcon("AlertTriangle", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="m21.73 18l-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3M12 9v4m0 4h.01"/></>));
export const ArrowLeft = createIcon("ArrowLeft", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="m12 19l-7-7l7-7m7 7H5"/></>));
export const ArrowRight = createIcon("ArrowRight", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 12h14m-7-7l7 7l-7 7"/></>));
export const BookOpen = createIcon("BookOpen", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 5v16m8.001-2A2 2 0 0 0 22 17V5a2 2 0 0 0-1.999-2L16 3.002A5 5 0 0 0 12 5a5 5 0 0 0-4-2H4a2 2 0 0 0-2 2v12a2 2 0 0 0 1.999 2H8a5 5 0 0 1 4 2a5 5 0 0 1 4-2z"/></>));
export const Building2 = createIcon("Building2", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M10 12h4m-4-4h4m0 13v-3a2 2 0 0 0-4 0v3"/><path fill="currentColor" d="M6 10H4a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-2"/><path fill="currentColor" d="M6 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16"/></g></>));
export const Calendar = createIcon("Calendar", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M8 2v3m8-3v3"/><rect fill="currentColor" width="18" height="18" x="3" y="3" rx="2"/><path fill="currentColor" d="M3 9h18"/></g></>));
export const Check = createIcon("Check", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M20 6L9 17l-5-5"/></>));
export const CheckCircle2 = createIcon("CheckCircle2", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><circle fill="currentColor" cx="12" cy="12" r="10"/><path fill="currentColor" d="m16 9l-5.5 5.5L8 12"/></g></>));
export const ChevronDown = createIcon("ChevronDown", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="m6 9l6 6l6-6"/></>));
export const ChevronLeft = createIcon("ChevronLeft", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="m15 18l-6-6l6-6"/></>));
export const ChevronRight = createIcon("ChevronRight", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="m9 18l6-6l-6-6"/></>));
export const Clock = createIcon("Clock", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><circle fill="currentColor" cx="12" cy="12" r="10"/><path fill="currentColor" d="M12 6v6l4 2"/></g></>));
export const Copy = createIcon("Copy", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><rect fill="currentColor" width="14" height="14" x="8" y="8" rx="2" ry="2"/><path fill="currentColor" d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></g></>));
export const Eye = createIcon("Eye", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M2.062 12.348a1 1 0 0 1 0-.696a10.75 10.75 0 0 1 19.876 0a1 1 0 0 1 0 .696a10.75 10.75 0 0 1-19.876 0"/><circle fill="currentColor" cx="12" cy="12" r="3"/></g></>));
export const EyeOff = createIcon("EyeOff", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M10.733 5.076a10.744 10.744 0 0 1 11.205 6.575a1 1 0 0 1 0 .696a10.8 10.8 0 0 1-1.444 2.49m-6.41-.679a3 3 0 0 1-4.242-4.242"/><path fill="currentColor" d="M17.479 17.499a10.75 10.75 0 0 1-15.417-5.151a1 1 0 0 1 0-.696a10.75 10.75 0 0 1 4.446-5.143M2 2l20 20"/></g></>));
export const File = createIcon("File", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"/><path fill="currentColor" d="M14 2v5a1 1 0 0 0 1 1h5"/></g></>));
export const FileCheck2 = createIcon("FileCheck2", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M4 22h14a2 2 0 0 0 2-2V7l-5-5H6a2 2 0 0 0-2 2v4"/><path fill="currentColor" d="M14 2v4a2 2 0 0 0 2 2h4M3 15l2 2l4-4"/></g></>));
export const FileEdit = createIcon("FileEdit", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M12.659 22H18a2 2 0 0 0 2-2V8a2.4 2.4 0 0 0-.706-1.706l-3.588-3.588A2.4 2.4 0 0 0 14 2H6a2 2 0 0 0-2 2v9.34"/><path fill="currentColor" d="M14 2v5a1 1 0 0 0 1 1h5m-9.622 4.622a1 1 0 0 1 3 3.003L8.36 20.637a2 2 0 0 1-.854.506l-2.867.837a.5.5 0 0 1-.62-.62l.836-2.869a2 2 0 0 1 .506-.853z"/></g></>));
export const FileQuestion = createIcon("FileQuestion", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"/><path fill="currentColor" d="M9 9.5a3 2.5 0 0 1 6 0c0 2-2 2-3 3.5m0 4h.01"/></g></>));
export const FileSearch = createIcon("FileSearch", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"/><path fill="currentColor" d="M14 2v5a1 1 0 0 0 1 1h5"/><circle fill="currentColor" cx="11.5" cy="14.5" r="2.5"/><path fill="currentColor" d="M13.3 16.3L15 18"/></g></>));
export const FileText = createIcon("FileText", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"/><path fill="currentColor" d="M14 2v5a1 1 0 0 0 1 1h5M10 9H8m8 4H8m8 4H8"/></g></>));
export const FolderOpen = createIcon("FolderOpen", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="m6 14l1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2"/></>));
export const HelpCircle = createIcon("HelpCircle", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><circle fill="currentColor" cx="12" cy="12" r="10"/><path fill="currentColor" d="M9 9.5a3 2.5 0 0 1 6 0c0 2-2 2-3 3.5m0 4h.01"/></g></>));
export const Info = createIcon("Info", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><circle fill="currentColor" cx="12" cy="12" r="10"/><path fill="currentColor" d="M12 16v-4m0-4h.01"/></g></>));
export const LayoutDashboard = createIcon("LayoutDashboard", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><rect fill="currentColor" width="7" height="9" x="3" y="3" rx="1"/><rect fill="currentColor" width="7" height="5" x="14" y="3" rx="1"/><rect fill="currentColor" width="7" height="9" x="14" y="12" rx="1"/><rect fill="currentColor" width="7" height="5" x="3" y="16" rx="1"/></g></>));
export const Lock = createIcon("Lock", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><rect fill="currentColor" width="18" height="11" x="3" y="11" rx="2" ry="2"/><path fill="currentColor" d="M7 11V7a5 5 0 0 1 10 0v4"/></g></>));
export const LogOut = createIcon("LogOut", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="m16 17l5-5l-5-5m5 5H9m0 9H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/></>));
export const MapPin = createIcon("MapPin", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle fill="currentColor" cx="12" cy="10" r="3"/></g></>));
export const Menu = createIcon("Menu", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 5h16M4 12h16M4 19h16"/></>));
export const Pencil = createIcon("Pencil", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497zM15 5l4 4"/></>));
export const Plus = createIcon("Plus", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 12h14m-7-7v14"/></>));
export const Quote = createIcon("Quote", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M16 3a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2a1 1 0 0 1 1 1v1a2 2 0 0 1-2 2a1 1 0 0 0-1 1v2a1 1 0 0 0 1 1a6 6 0 0 0 6-6V5a2 2 0 0 0-2-2zM5 3a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2a1 1 0 0 1 1 1v1a2 2 0 0 1-2 2a1 1 0 0 0-1 1v2a1 1 0 0 0 1 1a6 6 0 0 0 6-6V5a2 2 0 0 0-2-2z"/></>));
export const RefreshCw = createIcon("RefreshCw", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M3 12a9 9 0 0 1 9-9a9.75 9.75 0 0 1 6.74 2.74L21 8"/><path fill="currentColor" d="M21 3v5h-5m5 4a9 9 0 0 1-9 9a9.75 9.75 0 0 1-6.74-2.74L3 16"/><path fill="currentColor" d="M8 16H3v5"/></g></>));
export const Scale = createIcon("Scale", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M12 3v18m7-13l3 8a5 5 0 0 1-6 0zV7"/><path fill="currentColor" d="M3 7h1a17 17 0 0 0 8-2a17 17 0 0 0 8 2h1M5 8l3 8a5 5 0 0 1-6 0zV7m2 14h10"/></g></>));
export const Search = createIcon("Search", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="m21 21l-4.34-4.34"/><circle fill="currentColor" cx="11" cy="11" r="8"/></g></>));
export const ShieldCheck = createIcon("ShieldCheck", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path fill="currentColor" d="m9 12l2 2l4-4"/></g></>));
export const Sparkles = createIcon("Sparkles", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594zM20 2v4m2-2h-4"/><circle fill="currentColor" cx="4" cy="20" r="2"/></g></>));
export const Tag = createIcon("Tag", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z"/><circle cx="7.5" cy="7.5" r=".5" fill="currentColor"/></g></>));
export const Target = createIcon("Target", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><circle fill="currentColor" cx="12" cy="12" r="10"/><circle fill="currentColor" cx="12" cy="12" r="6"/><circle fill="currentColor" cx="12" cy="12" r="2"/></g></>));
export const Trash2 = createIcon("Trash2", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10 11v6m4-6v6m5-11v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6M3 6h18M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></>));
export const Upload = createIcon("Upload", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 3v12m5-7l-5-5l-5 5m14 7v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/></>));
export const User = createIcon("User", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle fill="currentColor" cx="12" cy="7" r="4"/></g></>));
export const X = createIcon("X", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M18 6L6 18M6 6l12 12"/></>));
export const Users = createIcon("Users", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle fill="currentColor" cx="9" cy="7" r="4"/><path fill="currentColor" d="M22 21v-2a4 4 0 0 0-3-3.87m-3-12a4 4 0 0 1 0 7.75"/></g></>));
export const Briefcase = createIcon("Briefcase", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M16 20H8a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2z"/><path fill="currentColor" d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/><line x1="12" x2="12" y1="12" y2="16"/><line x1="10" x2="14" y1="14" y2="14"/></g></>));
export const Filter = createIcon("Filter", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M22 3H2l8 9.46V19l4 2v-8.54z"/></>));
export const RotateCcw = createIcon("RotateCcw", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path fill="currentColor" d="M3 3v5h5"/></g></>));
export const ExternalLink = createIcon("ExternalLink", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><path fill="currentColor" d="M15 3h6v6m-11 5L21 3"/><path fill="currentColor" d="M10 3H6a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h13a2 2 0 0 0 2-2v-4"/></g></>));
export const ChevronUp = createIcon("ChevronUp", "0 0 24 24", (<><path fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="m18 15l-6-6l-6 6"/></>));
export const Database = createIcon("Database", "0 0 24 24", (<><g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"><ellipse fill="currentColor" cx="12" cy="5" rx="9" ry="3"/><path fill="currentColor" d="M3 5v14c0 1.66 4.03 3 9 3s9-1.34 9-3V5"/><path fill="currentColor" d="M3 12c0 1.66 4.03 3 9 3s9-1.34 9-3"/></g></>));
