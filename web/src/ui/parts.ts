/** The rooms of the settings: address, name, one sentence, and whether only an administrator sees it. */
export type Part = "you" | "people" | "payments" | "keys" | "machine" | "keyboard";
export const PARTS: [Part, string, string, boolean][] = [
  ["you", "You", "Your name, your password and where you are signed in.", false], ["people", "People", "Who may read papers, who may decide about money, and who looks after the office.", true],
  ["payments", "Office and payments", "What Milaan may do by itself. It starts with nothing.", false], ["keys", "Keys", "For another program that sends bills in or collects results.", false],
  ["machine", "This machine", "How it is doing, and what it holds.", false], ["keyboard", "Keyboard", "Every key that does something.", false]];
