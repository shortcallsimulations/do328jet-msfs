/// <reference types="@microsoft/msfs-types/pages/vcockpit/core/vcockpit" />
import { FSComponent, DisplayComponent, VNode, Subject, EventBus, KeyEventManager } from '@microsoft/msfs-sdk';
class Hello extends DisplayComponent<any> { private s = Subject.create('hi'); render(): VNode { return <div>{this.s}</div>; } }
class T extends BaseInstrument { get templateID(): string { return 'T'; }
  connectedCallback(): void { super.connectedCallback(); FSComponent.render(<Hello />, document.getElementById('InstrumentContent')); const b = new EventBus(); KeyEventManager.getManager(b).then(m => m.triggerKey('X', true, 1)); } }
registerInstrument('t-inst', T);
