import { Component, onWillStart, onWillUnmount, proxy, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { rpc } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

export class AttendanceDashboard extends Component {
   static template = "employee_attendance.AttendanceDashboard";
   props = useProps(standardActionServiceProps);

   setup() {
      this.action = useService("action");
      this.notification = useService("notification");

      this.state = proxy({
         loading: true,
         submitting: false,
         data: {},
         nowDisplay: "",
         todayDisplay: "",
         elapsedDisplay: "00:00:00",
         workMode: "wfo",
         notes: "",
      });

      this._clockInterval = null;

      onWillStart(async () => {
         this._updateClock();
         await this.loadDashboard();
         this._clockInterval = setInterval(() => this._updateClock(), 1000);
      });

      onWillUnmount(() => {
         if (this._clockInterval) {
            clearInterval(this._clockInterval);
         }
      });
   }

   _updateClock() {
      const now = new Date();
      this.state.nowDisplay = now.toLocaleTimeString("en-GB", {
         hour: "2-digit",
         minute: "2-digit",
         second: "2-digit",
      });
      this.state.todayDisplay = now.toLocaleDateString("en-US", {
         weekday: "long",
         year: "numeric",
         month: "long",
         day: "numeric",
      });

      const active = this.state.data?.active_session;
      if (active && active.check_in_epoch_ms) {
         const diffSec = Math.max(0, Math.floor((Date.now() - active.check_in_epoch_ms) / 1000));
         const h = String(Math.floor(diffSec / 3600)).padStart(2, "0");
         const m = String(Math.floor((diffSec % 3600) / 60)).padStart(2, "0");
         const s = String(diffSec % 60).padStart(2, "0");
         this.state.elapsedDisplay = `${h}:${m}:${s}`;
      } else {
         this.state.elapsedDisplay = "00:00:00";
      }
   }

   async loadDashboard() {
      this.state.loading = true;
      try {
         const data = await rpc("/api/attendance/dashboard", {});
         this.state.data = data;
         this._updateClock();
      } finally {
         this.state.loading = false;
      }
   }

   setWorkMode(mode) {
      this.state.workMode = mode;
   }

   async _getOptionalCoords() {
      if (!navigator.geolocation) {
         return { latitude: 0.0, longitude: 0.0 };
      }
      return new Promise((resolve) => {
         navigator.geolocation.getCurrentPosition(
            (pos) =>
               resolve({
                  latitude: pos.coords.latitude,
                  longitude: pos.coords.longitude,
               }),
            () => resolve({ latitude: 0.0, longitude: 0.0 }),
            { timeout: 2500 },
         );
      });
   }

   async onCheckIn() {
      if (this.state.submitting) return;
      this.state.submitting = true;
      try {
         const coords = await this._getOptionalCoords();
         const data = await rpc("/api/attendance/check_in", {
            work_mode: this.state.workMode,
            notes: this.state.notes,
            latitude: coords.latitude,
            longitude: coords.longitude,
         });
         this.state.data = data;
         this.state.notes = "";
         this._updateClock();
         this.notification.add(_t("Check-in recorded! Have a productive day."), {
            type: "success",
         });
      } catch (err) {
         this.notification.add(err?.data?.message || err?.message || _t("Check-in failed."), {
            type: "danger",
         });
      } finally {
         this.state.submitting = false;
      }
   }

   async onCheckOut() {
      if (this.state.submitting) return;
      this.state.submitting = true;
      try {
         const data = await rpc("/api/attendance/check_out", {
            notes: this.state.notes,
         });
         this.state.data = data;
         this.state.notes = "";
         this._updateClock();
         this.notification.add(_t("Check-out recorded! Great work today."), {
            type: "info",
         });
      } catch (err) {
         this.notification.add(err?.data?.message || err?.message || _t("Check-out failed."), {
            type: "danger",
         });
      } finally {
         this.state.submitting = false;
      }
   }

   openAction(xmlId) {
      this.action.doAction(xmlId);
   }

   openRecord(recordId) {
      this.action.doAction({
         type: "ir.actions.act_window",
         res_model: "attendance.record",
         res_id: recordId,
         views: [[false, "form"]],
         target: "current",
      });
   }
}

registry.category("actions").add("employee_attendance.dashboard", AttendanceDashboard);
