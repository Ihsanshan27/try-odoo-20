import { Component, onWillStart, onWillUnmount, proxy, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { rpc } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

const NUMPAD_KEYS = ["1", "2", "3", "4", "5", "6", "7", "8", "9"];

export class AttendanceKiosk extends Component {
    static template = "employee_attendance.AttendanceKiosk";
    props = useProps(standardActionServiceProps);

    numpadKeys = NUMPAD_KEYS;

    setup() {
        this.action = useService("action");
        this.notification = useService("notification");

        this.state = proxy({
            loading: true,
            submitting: false,
            companyName: "",
            employees: [],
            searchQuery: "",
            selectedEmployee: null,
            pin: "",
            pinError: "",
            greeting: null,
            countdown: 4,
            nowDisplay: "",
            todayDisplay: "",
        });

        this._clockInterval = null;
        this._resetTimer = null;

        onWillStart(async () => {
            this._updateClock();
            await this.loadEmployees();
            this._clockInterval = setInterval(() => this._updateClock(), 1000);
        });

        onWillUnmount(() => {
            if (this._clockInterval) {
                clearInterval(this._clockInterval);
            }
            this._clearResetTimer();
        });
    }

    get filteredEmployees() {
        const q = (this.state.searchQuery || "").trim().toLowerCase();
        if (!q) {
            return this.state.employees;
        }
        return this.state.employees.filter(
            (emp) =>
                (emp.name || "").toLowerCase().includes(q) ||
                (emp.employee_code || "").toLowerCase().includes(q) ||
                (emp.department_name || "").toLowerCase().includes(q)
        );
    }

    get maskedPin() {
        return "•".repeat(this.state.pin.length);
    }

    get workingCount() {
        return this.state.employees.filter((e) => e.current_state === "checked_in").length;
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
    }

    _clearResetTimer() {
        if (this._resetTimer) {
            clearInterval(this._resetTimer);
            this._resetTimer = null;
        }
    }

    async loadEmployees() {
        this.state.loading = true;
        try {
            const res = await rpc("/api/attendance/kiosk/employees", {});
            this.state.companyName = res.company_name || "";
            this.state.employees = res.employees || [];
        } catch (err) {
            this.notification.add(
                err?.data?.message || err?.message || _t("Failed to load employees."),
                { type: "danger" }
            );
        } finally {
            this.state.loading = false;
        }
    }

    selectEmployee(emp) {
        this.state.selectedEmployee = emp;
        this.state.pin = "";
        this.state.pinError = "";
    }

    cancelPin() {
        this.state.selectedEmployee = null;
        this.state.pin = "";
        this.state.pinError = "";
    }

    pressDigit(digit) {
        if (this.state.submitting) return;
        if (this.state.pin.length < 6) {
            this.state.pin += digit;
            this.state.pinError = "";
        }
    }

    clearPin() {
        if (this.state.submitting) return;
        this.state.pin = "";
        this.state.pinError = "";
    }

    backspacePin() {
        if (this.state.submitting) return;
        this.state.pin = this.state.pin.slice(0, -1);
        this.state.pinError = "";
    }

    async submitPin() {
        const emp = this.state.selectedEmployee;
        if (!emp || this.state.submitting) return;
        if (!this.state.pin) {
            this.state.pinError = _t("Please enter your PIN.");
            return;
        }

        this.state.submitting = true;
        this.state.pinError = "";
        try {
            const result = await rpc("/api/attendance/kiosk/toggle", {
                employee_id: emp.id,
                pin: this.state.pin,
            });
            this.state.selectedEmployee = null;
            this.state.pin = "";
            this.state.greeting = result;
            this.state.countdown = 4;
            this._clearResetTimer();
            this._resetTimer = setInterval(() => {
                if (this.state.countdown <= 1) {
                    this.dismissGreeting();
                } else {
                    this.state.countdown -= 1;
                }
            }, 1000);
            await this.loadEmployees();
        } catch (err) {
            this.state.pinError =
                err?.data?.message || err?.message || _t("Invalid PIN. Please try again.");
            this.state.pin = "";
        } finally {
            this.state.submitting = false;
        }
    }

    dismissGreeting() {
        this._clearResetTimer();
        this.state.greeting = null;
        this.state.searchQuery = "";
    }

    exitKiosk() {
        this._clearResetTimer();
        this.action.doAction("employee_attendance.action_attendance_dashboard", {
            clearBreadcrumbs: true,
        });
    }
}

registry.category("actions").add("employee_attendance.kiosk", AttendanceKiosk);
