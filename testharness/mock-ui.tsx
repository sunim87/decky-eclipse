export const staticClasses = { Title: 'title' };
export const PanelSection = ({ title, children }: any) => <section><h2>{title}</h2>{children}</section>;
export const PanelSectionRow = ({ children }: any) => <div>{children}</div>;
export const ButtonItem = ({ children, disabled, onClick, description }: any) =>
  <div><button disabled={disabled} onClick={onClick}>{children}</button>{description && <small>{description}</small>}</div>;
export const TextField = ({bShowClearAction, ...props}: any) => <input {...props} />;
import { createRoot } from 'react-dom/client';
export const ConfirmModal = ({strTitle,strDescription,children,strOKButtonText,strCancelButtonText,onOK,onCancel}:any) =>
  <div role="dialog"><h2>{strTitle}</h2>{strDescription}{children}<button onClick={onOK}>{strOKButtonText}</button><button onClick={onCancel}>{strCancelButtonText}</button></div>;
export const showModal = (content:any, parent:Window, props:{bNeverPopOut?:boolean}) => {
  if (!parent || parent===window || !props?.bNeverPopOut) throw Error('Dialog must stay in Quick Access');
  const element=parent.document.createElement('div');parent.document.body.append(element);
  const root=createRoot(element);root.render(content);
  let done!: () => void;
  const ClosedPromise = new Promise<void>(resolve => {done=resolve});
  return {Close:()=>{root.unmount();element.remove();done();},ClosedPromise,Update:(next:any)=>root.render(next)};
};

export const DialogButton = "button";
export const Focusable = "div";

export const Router = { MainRunningApp: undefined as any };
