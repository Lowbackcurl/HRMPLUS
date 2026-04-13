import { z } from "zod";

export const leaveSchema = z.object({
  leave_type: z.string().min(1, "Kies een verloftype"),
  start_date: z.string().min(1, "Begindatum vereist"),
  end_date:   z.string().min(1, "Einddatum vereist"),
  employee_note: z.string().optional(),
}).refine(d => !d.end_date || d.start_date <= d.end_date, {
  message: "Einddatum moet na begindatum liggen",
  path: ["end_date"],
});

export type LeaveForm = z.infer<typeof leaveSchema>;
