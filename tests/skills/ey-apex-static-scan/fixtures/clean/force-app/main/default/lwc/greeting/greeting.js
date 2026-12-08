import { LightningElement, api } from 'lwc';

export default class Greeting extends LightningElement {
    @api name;
    // this.template.innerHTML = 'not code';
    get label() {
        return `Hello ${this.name}, eval(x) is just text`;
    }
}
